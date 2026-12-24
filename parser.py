
import pdfplumber
from docx import Document
import os
import re


# ==============================
# 1. Extract Text from CV
# ==============================

def extract_text(file_path):

    if not os.path.exists(file_path):
        raise FileNotFoundError("CV file not found!")

    file_extension = os.path.splitext(file_path)[1].lower()
    text = ""

    if file_extension == ".pdf":

        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

        extracted_text = text.strip()

        if not extracted_text:
            raise ValueError(
                "SCANNED_PDF: No extractable text was found. "
                "The PDF may be scanned or image-based."
            )

        return extracted_text

    elif file_extension == ".docx":

        document = Document(file_path)

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

        # Many CVs keep skills inside tables
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + "\n"

        extracted_text = text.strip()

        if not extracted_text:
            raise ValueError(
                "EMPTY_DOCX: No text was found in this DOCX file."
            )

        return extracted_text

    else:
        raise ValueError("Unsupported file format!")


# ==============================
# 2. Skill Dictionary
# ==============================

SKILL_ALIASES = {
    "python": ["python", "python3"],
    "c_plus_plus": ["c++", "c/c++", "cpp", "c plus plus", "c_plus_plus"],
    "sql": ["sql", "mysql", "postgresql", "postgres", "sqlite", "sql server"],
    "linux": ["linux", "ubuntu", "kali linux", "bash scripting"],
    "machine_learning": ["machine learning", "machine_learning", "scikit-learn",
                         "sklearn", "ml"],
    "deep_learning": ["deep learning", "deep_learning", "tensorflow", "pytorch",
                      "keras", "neural networks", "cnn"],
    "data_analysis": ["data analysis", "data_analysis", "data analytics",
                      "pandas", "numpy"],
    "opencv": ["opencv", "open cv", "cv2"],
    "excel": ["excel", "microsoft excel", "ms excel"],
    "power_bi": ["power bi", "powerbi", "power_bi"],
    "networking": ["networking", "computer networking", "tcp/ip",
                   "routing and switching", "lan/wan"],
    "ccna": ["ccna"],
    "cybersecurity": ["cybersecurity", "cyber security", "information security"],
    "penetration_testing": ["penetration testing", "pentesting", "pen testing",
                            "ethical hacking"],
    "soc_operations": ["soc operations", "soc", "siem", "incident response",
                       "security operations"],
    "wireshark": ["wireshark"],
    "git": ["git", "github", "gitlab"],
    "docker": ["docker", "containerization"],
    "django": ["django"],
    "flask": ["flask"],
    "html_css": ["html/css", "html css", "html and css", "html & css",
                 "html5/css3"],
    "javascript": ["javascript", "java script", "js", "es6"],
    "react": ["react", "react.js", "reactjs"],
    "flutter": ["flutter"],
    "oop": ["oop", "object oriented programming", "object-oriented programming",
            "object oriented"],
    "ui_ux": ["ui/ux", "ui ux", "ux/ui", "ui and ux", "ui & ux"],
    "figma": ["figma"],
    "aws": ["aws", "amazon web services"]
}

# A skill is also detected when ALL of these terms appear separately
# (e.g. "HTML, CSS, JavaScript" never contains the phrase "html/css")
SKILL_ALL_OF = {
    "html_css": ["html", "css"],
    "ui_ux": ["ui", "ux"],
}


# ==============================
# 3. Extract and Normalize Skills
# ==============================

def _contains(text, term):

    pattern = (
        r'(?<![a-zA-Z0-9_])'
        + re.escape(term)
        + r'(?![a-zA-Z0-9_])'
    )

    return re.search(pattern, text, re.IGNORECASE) is not None


def extract_skills(text):

    found_skills = []

    for skill, aliases in SKILL_ALIASES.items():

        if any(_contains(text, alias) for alias in aliases):
            found_skills.append(skill)

        elif skill in SKILL_ALL_OF and all(
            _contains(text, term) for term in SKILL_ALL_OF[skill]
        ):
            found_skills.append(skill)

    return found_skills


# ==============================
# 4. Command-line check (scoring lives in scoring.pl)
# ==============================

if __name__ == "__main__":

    cv_path = input("Enter CV file path: ").strip().strip('"')

    try:
        print("Detected Skills:", extract_skills(extract_text(cv_path)))
    except (ValueError, FileNotFoundError) as e:
        print("Error:", e)
