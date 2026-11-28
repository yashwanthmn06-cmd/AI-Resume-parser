import re
import json
import pymupdf
import streamlit as st

# ---------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------

st.set_page_config(
    page_title="AI Resume Parser",
    page_icon="📄",
    layout="wide"
)

st.title("📄 AI Resume Parser")
st.write("Upload a resume and automatically extract and analyze its details.")

# ---------------------------------------
# SECTION 1: PDF TEXT EXTRACTION
# ---------------------------------------

def extract_text(pdf_bytes):
    document = pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    text = ""

    for page in document:
        text += page.get_text() + "\n"

    document.close()
    return text


# ---------------------------------------
# SECTION 2: PERSONAL DETAILS
# ---------------------------------------

def extract_personal_details(text):

    details = {}

    email = re.search(
        r'[\w.-]+@[\w.-]+\.\w+',
        text
    )

    phone = re.search(
        r'(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)',
        text
    )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    name = lines[0] if lines else "Not found"

    location = re.search(
        r'(?im)^(?:location|address|city)\s*:\s*(.+)$',
        text
    )

    details["Name"] = name
    details["Email"] = email.group() if email else "Not found"
    details["Phone"] = phone.group() if phone else "Not found"
    details["Location"] = (
        location.group(1).strip()
        if location else "Not found"
    )

    return details


# ---------------------------------------
# SECTION 3: RESUME SECTION EXTRACTION
# ---------------------------------------

SECTION_ALIASES = {
    "Skills": [
        "skills", "technical skills", "key skills",
        "core competencies"
    ],
    "Education": [
        "education", "academic background",
        "educational qualifications"
    ],
    "Projects": [
        "projects", "personal projects",
        "academic projects"
    ],
    "Experience": [
        "experience", "work experience",
        "professional experience", "internship"
    ],
    "Certifications": [
        "certifications", "certificates",
        "courses", "licenses and certifications"
    ]
}


def extract_sections(text):

    sections = {name: [] for name in SECTION_ALIASES}

    current_section = None

    for line in text.splitlines():

        cleaned = line.strip()

        if not cleaned:
            continue

        heading = cleaned.lower().strip(": ")

        found_section = None

        for section, aliases in SECTION_ALIASES.items():
            if heading in aliases:
                found_section = section
                break

        if found_section:
            current_section = found_section
            continue

        if current_section:
            sections[current_section].append(cleaned)

    # Convert lists into readable text
    for section in sections:
        sections[section] = "\n".join(sections[section])

    return sections


# ---------------------------------------
# SECTION 4: ORGANIZE DATA
# ---------------------------------------

def organize_data(details, sections):

    resume_data = {
        "Personal Details": details,
        "Resume Sections": sections
    }

    return resume_data


# ---------------------------------------
# SECTION 5: JOB DESCRIPTION MATCHING
# ---------------------------------------

def analyze_resume(resume_text, job_description):

    resume_words = set(
        re.findall(r'\b[a-zA-Z][a-zA-Z0-9+#.]*\b',
                   resume_text.lower())
    )

    job_words = set(
        re.findall(r'\b[a-zA-Z][a-zA-Z0-9+#.]*\b',
                   job_description.lower())
    )

    # Ignore common words
    stop_words = {
        "the", "and", "for", "with", "are",
        "you", "your", "this", "that", "will",
        "have", "has", "our", "from", "who",
        "can", "all", "job", "role", "work",
        "ability", "good", "strong", "years",
        "using", "required", "skills"
    }

    important_words = job_words - stop_words

    matched = important_words.intersection(resume_words)
    missing = important_words - resume_words

    if important_words:
        score = round(
            len(matched) / len(important_words) * 100,
            2
        )
    else:
        score = 0

    return score, sorted(matched), sorted(missing)


# ---------------------------------------
# SECTION 6: RESUME UPLOAD INTERFACE
# ---------------------------------------

uploaded_file = st.file_uploader(
    "Upload your resume (PDF)",
    type=["pdf"]
)

if uploaded_file:

    try:
        pdf_bytes = uploaded_file.getvalue()

        with st.spinner("Analyzing your resume..."):

            resume_text = extract_text(pdf_bytes)

            if not resume_text.strip():
                st.error(
                    "No readable text found. "
                    "This may be a scanned PDF."
                )
                st.stop()

            personal_details = extract_personal_details(
                resume_text
            )

            resume_sections = extract_sections(
                resume_text
            )

            resume_data = organize_data(
                personal_details,
                resume_sections
            )

        st.success("Resume uploaded and processed successfully!")

        # Personal details
        st.header("1. Personal Details")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Name:**", personal_details["Name"])
            st.write("**Email:**", personal_details["Email"])

        with col2:
            st.write("**Phone:**", personal_details["Phone"])
            st.write("**Location:**", personal_details["Location"])

        # Resume sections
        st.header("2. Resume Sections")

        for section, content in resume_sections.items():

            with st.expander(section):

                if content:
                    st.text(content)
                else:
                    st.info(
                        f"No {section.lower()} section detected."
                    )

        # Raw extracted text
        with st.expander("View complete extracted resume text"):
            st.text(resume_text)

        # JSON download
        st.header("3. Download Extracted Data")

        json_data = json.dumps(
            resume_data,
            indent=4,
            ensure_ascii=False
        )

        st.download_button(
            label="Download Resume Data (JSON)",
            data=json_data,
            file_name="resume_data.json",
            mime="application/json"
        )

        # Job description matching
        st.header("4. Job Description Matching")

        job_description = st.text_area(
            "Paste the job description here",
            height=180,
            placeholder="Paste the required job skills and qualifications..."
        )

        if st.button("Analyze Resume"):

            if not job_description.strip():
                st.warning("Please enter a job description.")

            else:

                score, matched, missing = analyze_resume(
                    resume_text,
                    job_description
                )

                st.subheader("Resume Match Analysis")

                st.metric(
                    "Keyword Match Score",
                    f"{score}%"
                )

                st.caption(
                    "This is a simple keyword-overlap score, "
                    "not an assessment of overall candidate suitability."
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Matched keywords**")
                    if matched:
                        st.write(", ".join(matched))
                    else:
                        st.write("No matching keywords found.")

                with col2:
                    st.write("**Missing keywords**")
                    if missing:
                        st.write(", ".join(missing))
                    else:
                        st.write("No missing keywords found.")

        st.success("Resume analysis completed!")

    except Exception as error:
        st.error(f"An error occurred: {error}")

else:
    st.info("Please upload a PDF resume to get started.")

st.divider()

st.caption("AI Resume Parser | Python | PyMuPDF | Streamlit")
