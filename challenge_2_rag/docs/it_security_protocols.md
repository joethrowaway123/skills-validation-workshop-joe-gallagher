# NovaCorp Technologies — Information Security & IT Protocols

**Document ID:** `SEC-2026-V4`  
**Effective Date:** February 1, 2026  
**Category:** IT & Cyber Security  
**Classification:** Confidential  

---

## 1. Authentication & Identity Access Management (IAM)

NovaCorp enforces strict Zero Trust Architecture (ZTA) across all corporate systems, cloud infrastructure, and client environments.

### 1.1 Multi-Factor Authentication (MFA) Requirements
- **Mandatory Hardware Security Keys:** All corporate Google Workspace, AWS, and GCP accounts require physical FIDO2 / WebAuthn hardware security keys (e.g., Google Titan or YubiKey 5 Series).
- SMS and voice-call verification are strictly prohibited as secondary authentication factors due to SIM-swap vulnerabilities.
- Authenticator application TOTP (Google Authenticator) is permitted as a temporary backup only upon explicit IT Helpdesk approval.

### 1.2 Password & Passphrase Standards
- Minimum passphrase length is **16 characters** incorporating uppercase, lowercase, numbers, and symbols.
- Standard employee accounts do not require mandatory periodic rotation unless a compromise is suspected.
- **Privileged / Root / Admin accounts** must rotate credentials every **90 calendar days**.

---

## 2. Endpoint & Device Security Guidelines

### 2.1 Encryption & Device Enrollment
- All corporate laptops and workstations must be enrolled in NovaCorp Mobile Device Management (MDM - Jamf for macOS, Intune for Windows/Linux).
- Full-Disk Encryption (Apple FileVault 2 / Microsoft BitLocker / LUKS) with 256-bit AES encryption is mandatory on 100% of managed machines.

### 2.2 Inactivity Locks & Software Policy
- Screen locks must automatically activate after a maximum of **5 minutes of inactivity**.
- Installation of unvetted third-party software, browser extensions, or peer-to-peer applications without security team approval is strictly prohibited.

---

## 3. Data Classification & Protection Tiers

NovaCorp classifies all data assets into four distinct tiers:

| Level | Classification | Definition & Examples | Protection Controls |
| :--- | :--- | :--- | :--- |
| **Tier 1** | **Public** | Marketing brochures, published blog posts, open-source code. | No special restrictions. |
| **Tier 2** | **Internal** | General employee memos, non-sensitive project roadmaps, organization charts. | Access restricted to authenticated employees. |
| **Tier 3** | **Confidential** | Customer PII, financial ledgers, vendor contracts, internal architecture diagrams. | Role-Based Access Control (RBAC), TLS 1.3 in transit, AES-256 at rest. |
| **Tier 4** | **Restricted** | Production database credentials, cryptographic keys, health records, board minutes. | Customer-Managed Encryption Keys (CMEK), mandatory MFA step-up, strict audit logging. |

---

## 4. Security Incident Response & Escalation SLA

### 4.1 Incident Severity Levels & Response Timelines

- **Severity 0 (Critical Breach / Active Ransomware / Data Exfiltration):**
  - **SLA Response:** Within **15 minutes**.
  - **Action:** Immediate network isolation of affected hosts, CISO emergency bridge, customer notification within 24 hours.
- **Severity 1 (High / Account Compromise / Vulnerability in Production):**
  - **SLA Response:** Within **1 hour**.
  - **Action:** Credential revocation, patch deployment, root-cause analysis within 48 hours.
- **Severity 2 (Medium / Phishing Attempt / Policy Violation):**
  - **SLA Response:** Within **4 hours**.
  - **Action:** Security review, IOC blocking, log investigation.

### 4.2 How to Report Incidents
- Send an urgent email to `security-incident@novacorp.com`.
- Page the 24/7 Security Operations Center (SOC) on Slack channel `#soc-urgent` or phone hotline `+1 (800) 555-NOVA-SOC`.
