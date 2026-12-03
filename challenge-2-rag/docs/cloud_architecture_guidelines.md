# NovaCorp Technologies — Cloud Architecture & Infrastructure Guidelines

**Document ID:** `ARCH-2026-V2`  
**Effective Date:** March 1, 2026  
**Category:** Cloud Engineering & DevOps  
**Classification:** Internal  

---

## 1. Google Cloud Platform (GCP) Deployment Standards

All cloud infrastructure at NovaCorp must adhere to infrastructure-as-code (Terraform) governance and multi-region resilience patterns.

### 1.1 Multi-Region High Availability
- **Primary Production Region:** `us-central1` (Iowa).
- **Secondary Failover Region:** `us-east4` (Northern Virginia).
- Core stateful workloads must utilize global Spanner instances or cross-region BigQuery replication datasets.

### 1.2 Cloud Storage (GCS) Security & Lifecycle Policies
- **Uniform Bucket-Level Access (UBLA):** Must be enabled on 100% of GCS buckets.
- **Public Access Prevention (PAP):** Must be set to `enforced` on all buckets storing corporate, telemetry, or client documents.
- **Automated Lifecycle Transitions:**
  - Standard Storage $\rightarrow$ Nearline Storage: After **90 days**.
  - Nearline Storage $\rightarrow$ Coldline / Archive Storage: After **365 days**.
  - Object Deletion / Purge: After **7 years (2,555 days)** for audit compliance.

---

## 2. CI/CD Deployment Rules & Safety Guardrails

### 2.1 GitOps & Approval Matrix
- Direct commits or pushes to `main` / `production` branches are blocked by branch protection rules.
- Pull Requests (PRs) targeting staging or production require a minimum of **2 peer approvals**, with at least one senior code owner.
- Automated static security analysis (SAST) and container vulnerability scanning must complete with 0 high/critical findings before deployment.

### 2.2 Canary Deployments & Automated Rollback
- Production rollouts must follow a phased canary strategy (10% $\rightarrow$ 25% $\rightarrow$ 50% $\rightarrow$ 100%).
- Automated rollback triggers if the error rate exceeds **0.5%** or if latency $p99$ degrades by more than **20%** over a 5-minute sampling window.

---

## 3. Disaster Recovery (DR) Metrics

| Service Tier | Description | Target RTO (Recovery Time Objective) | Target RPO (Recovery Point Objective) | Backup Frequency |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1 (Mission Critical)** | Customer API, Auth, Billing | $\le$ **30 minutes** | $\le$ **5 minutes** | Continuous cross-region replication |
| **Tier 2 (Core Business)** | Analytics Engine, Reporting | $\le$ **2 hours** | $\le$ **1 hour** | Hourly snapshot backups |
| **Tier 3 (Internal / Batch)** | Log Archives, Dev Sandboxes | $\le$ **24 hours** | $\le$ **24 hours** | Daily snapshots |
