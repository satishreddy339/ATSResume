"""Deterministic Job Description Intelligence Engine (100% offline capable)."""
from __future__ import annotations

import re
import uuid

from app.models.schemas import JobDescriptionAnalysis, utc_now_iso

# Curated technical taxonomy across requested categories
TECH_TAXONOMY: dict[str, list[str]] = {
    "Cloud Platforms": [
        "AWS", "Azure", "GCP", "Google Cloud", "EKS", "AKS", "GKE", "EC2", "S3", "RDS",
        "VPC", "IAM", "CloudWatch", "Lambda", "CloudFormation", "Entra ID", "VNet",
        "Key Vault", "Cloud Storage", "Oracle Cloud", "OCI", "Alibaba Cloud",
    ],
    "DevOps & CI/CD": [
        "DevOps", "GitOps", "Jenkins", "Argo CD", "ArgoCD", "GitHub Actions", "GitLab CI",
        "CircleCI", "Azure DevOps", "Spinnaker", "Flux", "Helm", "Docker", "Podman",
        "Linux", "Blue-Green", "Canary", "CI/CD", "Release Management",
    ],
    "Infrastructure as Code": [
        "Terraform", "OpenTofu", "Ansible", "Pulumi", "Crossplane", "Packer", "Bicep",
        "CloudFormation", "Policy as Code", "Remote State", "Reusable Modules",
    ],
    "Containers & Orchestration": [
        "Kubernetes", "OpenShift", "Rancher", "EKS", "AKS", "GKE", "Helm", "Docker",
        "Containerd", "Istio", "Linkerd", "Service Mesh", "Karpenter", "Kustomize",
    ],
    "Programming & Scripting": [
        "Python", "Bash", "Shell", "Go", "Golang", "Java", "TypeScript", "JavaScript",
        "PowerShell", "YAML", "JSON", "SQL", "Groovy", "Ruby", "Rust", "C#",
    ],
    "Security & Compliance": [
        "HashiCorp Vault", "Vault", "Trivy", "SonarQube", "OPA", "Open Policy Agent",
        "Kyverno", "Falco", "RBAC", "PCI-DSS", "SOC 2", "ISO 27001", "HIPAA", "GDPR",
        "Snyk", "Prisma Cloud", "Wiz", "mTLS", "TLS", "SSL", "OAuth2", "JWT", "SAST", "DAST",
        "DevSecOps", "Least Privilege", "Zero Trust", "Checkov", "KMS",
    ],
    "Networking & API Gateways": [
        "Kong API Gateway", "Kong", "NGINX", "Envoy", "APIGee", "AWS API Gateway",
        "DNS", "Load Balancing", "VPC", "VNet", "TCP/IP", "BGP", "WAF", "CDN", "Ingress",
    ],
    "Observability": [
        "Prometheus", "Grafana", "OpenTelemetry", "ELK Stack", "Elasticsearch", "Logstash",
        "Kibana", "Datadog", "Dynatrace", "New Relic", "Splunk", "Jaeger", "Loki", "Tempo",
        "PagerDuty", "Opsgenie", "Alertmanager", "SLO", "SLI",
    ],
    "Databases & Streaming": [
        "PostgreSQL", "MySQL", "Oracle", "MongoDB", "Redis", "DynamoDB", "Kafka",
        "Confluent Platform", "RabbitMQ", "Cassandra", "Snowflake", "BigQuery",
    ],
    "AI/ML, MLOps & LLMOps": [
        "MLOps", "LLMOps", "MLflow", "Kubeflow", "vLLM", "LiteLLM", "Ray", "SageMaker",
        "Vertex AI", "Azure ML", "LangChain", "Airflow", "Vector Database", "RAG",
        "Model Governance", "GPU", "CUDA", "Triton",
    ],
}

NON_TECH_KEYWORDS = [
    "stakeholder management", "communication", "leadership", "collaboration",
    "problem-solving", "problem solving", "project management", "mentoring",
    "incident management", "runbook", "cross-functional", "documentation",
    "agile", "scrum", "ownership", "negotiation", "architecture review",
]

CERT_PATTERNS = [
    r"AWS Certified Solutions Architect(?:\s*[-–]\s*(?:Associate|Professional))?",
    r"AWS Certified Security\s*[-–]\s*Specialty",
    r"AWS Certified DevOps Engineer(?:\s*[-–]\s*Professional)?",
    r"Certified Kubernetes Administrator\s*(?:\(CKA\))?",
    r"Certified Kubernetes Security Specialist\s*(?:\(CKS\))?",
    r"\bCKA\b", r"\bCKS\b", r"\bCKAD\b",
    r"HashiCorp Certified:\s*Terraform Associate",
    r"Terraform Associate",
    r"Azure Solutions Architect(?:\s+Expert)?",
    r"Google Cloud Professional Cloud Architect",
    r"CISSP", r"CISM", r"PMP", r"ITIL",
]

EDU_PATTERNS = [
    r"Bachelor(?:'s)?(?:\s+of\s+(?:Science|Technology|Engineering))?[^\n.;,]*",
    r"Master(?:'s)?(?:\s+of\s+(?:Science|Technology|Engineering|Business))?[^\n.;,]*",
    r"B\.?\s*Tech|B\.?\s*E\.?|M\.?\s*Tech|B\.?\s*S\.?|M\.?\s*S\.?|Ph\.?\s*D\.?",
]


def _word_match(term: str, text: str) -> bool:
    escaped = re.escape(term)
    pattern = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
    return bool(re.search(pattern, text, re.IGNORECASE))


def _detect_sections(raw_text: str) -> tuple[list[str], list[str]]:
    mandatory: list[str] = []
    preferred: list[str] = []
    mode = "mandatory"

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        if any(h in low for h in ("preferred", "nice to have", "bonus", "desired", "good to have", "plus")):
            if len(line) < 55:
                mode = "preferred"
                continue
        elif any(h in low for h in ("mandatory", "required", "must have", "minimum qualifications", "requirements")):
            if len(line) < 55:
                mode = "mandatory"
                continue
        elif any(h in low for h in ("non-technical", "soft skills", "leadership", "education", "about us", "benefits")):
            if len(line) < 55:
                mode = "other"
                continue

        is_bullet = bool(re.match(r"^[•\-*–—]\s+", line))
        clean = re.sub(r"^[•\-*–—]\s+", "", line).strip()
        if is_bullet and len(clean) >= 8:
            if mode == "mandatory":
                mandatory.append(clean)
            elif mode == "preferred":
                preferred.append(clean)

    return mandatory, preferred


def analyze_job_description(raw_text: str, title: str = "", company: str = "") -> JobDescriptionAnalysis:
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    if not title and lines:
        title = lines[0][:120]

    # Years of experience
    min_years: int | None = None
    ym = re.search(r"(\d+)\s*(?:\+|[-–—]\s*\d+)?\s*\+?\s*years?\s+(?:of\s+)?(?:hands-on\s+)?experience", raw_text, re.I)
    if ym:
        min_years = int(ym.group(1))
    else:
        ym2 = re.search(r"experience\s*:\s*(\d+)", raw_text, re.I)
        if ym2:
            min_years = int(ym2.group(1))

    mandatory, preferred = _detect_sections(raw_text)

    # Categorized technical keywords
    tech_keywords: dict[str, list[str]] = {}
    all_kw_seen: set[str] = set()
    all_keywords: list[str] = []

    for cat, terms in TECH_TAXONOMY.items():
        matched: list[str] = []
        for t in terms:
            if _word_match(t, raw_text):
                matched.append(t)
                if t.lower() not in all_kw_seen:
                    all_kw_seen.add(t.lower())
                    all_keywords.append(t)
        if matched:
            tech_keywords[cat] = matched

    non_tech: list[str] = []
    for nt in NON_TECH_KEYWORDS:
        if _word_match(nt, raw_text):
            non_tech.append(nt)
            if nt.lower() not in all_kw_seen:
                all_kw_seen.add(nt.lower())
                all_keywords.append(nt)

    # Certifications split by mandatory/preferred blocks
    req_certs: list[str] = []
    pref_certs: list[str] = []
    mandatory_blob = "\n".join(mandatory)
    preferred_blob = "\n".join(preferred)

    for pat in CERT_PATTERNS:
        for m in re.finditer(pat, mandatory_blob, re.I):
            c = m.group(0).strip()
            if c not in req_certs:
                req_certs.append(c)
        for m in re.finditer(pat, preferred_blob, re.I):
            c = m.group(0).strip()
            if c not in pref_certs and c not in req_certs:
                pref_certs.append(c)
        if not req_certs and not pref_certs:
            for m in re.finditer(pat, raw_text, re.I):
                c = m.group(0).strip()
                if c not in req_certs:
                    req_certs.append(c)

    # Education
    req_edu: list[str] = []
    for pat in EDU_PATTERNS:
        for m in re.finditer(pat, raw_text, re.I):
            e = m.group(0).strip(" .;,")
            if e and e not in req_edu and len(e) <= 100:
                req_edu.append(e)

    return JobDescriptionAnalysis(
        id=str(uuid.uuid4()),
        title=title,
        company=company,
        raw_text=raw_text,
        min_years_experience=min_years,
        required_education=req_edu[:4],
        required_certifications=req_certs,
        preferred_certifications=pref_certs,
        mandatory_requirements=mandatory,
        preferred_requirements=preferred,
        technical_keywords=tech_keywords,
        non_technical_keywords=non_tech,
        all_keywords=all_keywords,
        created_at=utc_now_iso(),
    )
