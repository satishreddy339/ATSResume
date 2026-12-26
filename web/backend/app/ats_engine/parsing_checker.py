"""Resume parsing compatibility checker validating extracted entity completeness."""
from __future__ import annotations

from app.models.schemas import ATSIssue, IssueSeverity, StructuredResume

ALL_ECOSYSTEMS = ["Workday", "Greenhouse", "Lever", "iCIMS", "SmartRecruiters", "Taleo", "Oracle Recruiting Cloud", "SAP SuccessFactors"]


def check_parsing(structured: StructuredResume, text: str) -> tuple[list[ATSIssue], float]:
    issues: list[ATSIssue] = []
    score = 100.0

    if len(text.strip()) < 100:
        issues.append(ATSIssue(
            code="PRS_EMPTY_CONTENT",
            category="parsing",
            severity=IssueSeverity.CRITICAL,
            title="Insufficient Extractable Text",
            description="Fewer than 100 characters of readable text were extracted from the resume.",
            recommendation="Ensure the resume is a text-based DOCX or PDF and not a scanned/locked image.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        return issues, 10.0

    # Contact checks
    if not structured.contact.full_name:
        issues.append(ATSIssue(
            code="PRS_MISSING_NAME",
            category="parsing",
            severity=IssueSeverity.HIGH,
            title="Candidate Name Not Clearly Detected",
            description="Parser could not reliably identify your full name near the top of the document body.",
            recommendation="Place your full name on the very first line of the document body in plain text.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 12

    if not structured.contact.email:
        issues.append(ATSIssue(
            code="PRS_MISSING_EMAIL",
            category="parsing",
            severity=IssueSeverity.CRITICAL,
            title="Email Address Missing or Unparseable",
            description="No valid email address was extracted from the resume.",
            recommendation="Include a standard plain-text email address at the top of the document body.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 18

    if not structured.contact.phone:
        issues.append(ATSIssue(
            code="PRS_MISSING_PHONE",
            category="parsing",
            severity=IssueSeverity.MEDIUM,
            title="Phone Number Missing or Unparseable",
            description="No phone number was detected in the contact block.",
            recommendation="Include a clearly formatted phone number with country code if applying internationally.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 7

    if not structured.contact.location:
        issues.append(ATSIssue(
            code="PRS_MISSING_LOCATION",
            category="parsing",
            severity=IssueSeverity.LOW,
            title="Location Not Detected",
            description="City/Country location was not clearly extracted.",
            recommendation="Add City, Country/State in your contact header (full street address is unnecessary).",
        ))
        score -= 4

    # Core section checks
    if not structured.summary:
        issues.append(ATSIssue(
            code="PRS_MISSING_SUMMARY",
            category="parsing",
            severity=IssueSeverity.LOW,
            title="Professional Summary Section Not Detected",
            description="A dedicated summary helps both parsers and recruiters quickly classify your role alignment.",
            recommendation="Add a 'Professional Summary' section (2–4 concise, evidence-based sentences).",
        ))
        score -= 5

    if not structured.skills:
        issues.append(ATSIssue(
            code="PRS_MISSING_SKILLS",
            category="parsing",
            severity=IssueSeverity.HIGH,
            title="Technical Skills Section Missing",
            description="No structured skills list could be extracted.",
            recommendation="Add a 'Technical Skills' section with comma-separated, categorized skill keywords.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 14

    if not structured.experience:
        issues.append(ATSIssue(
            code="PRS_MISSING_EXPERIENCE",
            category="parsing",
            severity=IssueSeverity.CRITICAL,
            title="Professional Experience Not Parsed",
            description="No structured employment entries were identified.",
            recommendation="Use the heading 'Professional Experience' and format each role as: Job Title | Company | Mon YYYY - Mon YYYY.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 28
    else:
        missing_company = sum(1 for e in structured.experience if not e.company)
        missing_dates = sum(1 for e in structured.experience if not e.dates_raw)
        if missing_company > 0:
            issues.append(ATSIssue(
                code="PRS_MISSING_COMPANY",
                category="parsing",
                severity=IssueSeverity.MEDIUM,
                title=f"{missing_company} Experience Entry Missing Company Name",
                description="One or more roles lacked a cleanly separated company name.",
                recommendation="Place Job Title, Company Name, and Dates on clear pipe-separated lines.",
                ats_ecosystems_impacted=ALL_ECOSYSTEMS,
            ))
            score -= min(12, missing_company * 4)
        if missing_dates > 0:
            issues.append(ATSIssue(
                code="PRS_MISSING_DATES",
                category="parsing",
                severity=IssueSeverity.MEDIUM,
                title=f"{missing_dates} Experience Entry Missing Dates",
                description="Missing or unparseable employment dates reduce tenure calculation accuracy.",
                recommendation="Format dates explicitly as 'Mon YYYY - Mon YYYY' or 'Mon YYYY - Present'.",
                ats_ecosystems_impacted=ALL_ECOSYSTEMS,
            ))
            score -= min(12, missing_dates * 4)

    if not structured.education:
        issues.append(ATSIssue(
            code="PRS_MISSING_EDUCATION",
            category="parsing",
            severity=IssueSeverity.MEDIUM,
            title="Education Section Not Detected",
            description="No education entry was extracted.",
            recommendation="Add an 'Education' section listing degree, institution, and graduation year.",
        ))
        score -= 8

    return issues, round(max(0.0, min(100.0, score)), 1)
