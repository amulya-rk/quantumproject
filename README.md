# Quantum Concept Drift Detection in Streaming Data using Hybrid Quantum–Classical Machine Learning

**Department of Computer Science and Engineering, Siddaganga Institute of Technology (SIT), Tumakuru**  
**Under the Guidance of**: Dr. K. Bhargavi, Associate Professor, Dept. of CSE, SIT, Tumakuru  
**Project Team**: Amulya RK (1SI23CS016), Deeksha SS (1SI23CS043), Harshini GS (1SI23CS059), J Srushti (1SI23CS072)

---

## 🌟 The 9-Block Design Framework Implementation

This project implements the complete **Design Framework** specified in the presentation:

```
┌─────────────────────────────────┐     HTTP Requests     ┌─────────────────────────────────┐
│ 1. Data Source Layer            │ ────────────────────> │ 2. Data Ingestion Layer         │
│ Local Web Application (:8001)   │                       │ Request Capture & Telemetry     │
│ - Registration, Login, Profile  │                       │ - In-memory buffer              │
│ - REST APIs & Attack Generator  │                       │ - Persist to telemetry.db       │
└─────────────────────────────────┘                       └────────────────┬────────────────┘
                                                                           │
                                                                           ▼
┌─────────────────────────────────┐     Sliding Windows   ┌─────────────────────────────────┐
│ 4. Windowing Layer              │ <──────────────────── │ 3. Feature Engineering Layer    │
│ Sliding Time Windows            │                       │ 16 Traffic Features             │
│ - Sizes: 5s / 10s / 30s / 60s   │                       │ - Rate, response time, status,  │
│ - Reference (W_ref) & Current   │                       │   failed logins, entropy, etc.  │
└────────────────┬────────────────┘                       └─────────────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ 5. Hybrid Quantum-Classical Drift Detection Engine                                        │
│  ├─ Classical Module: Jensen-Shannon Divergence (JSD), Wasserstein (W1), Z-Scores, PSI    │
│  ├─ Quantum Module: Density Matrix ρ, Hermiticity Tr(ρ)=1, Quantum Fidelity, Trace Dist   │
│  └─ Hybrid Fusion: S_hybrid = α · S_classical + β · S_quantum  (α, β configurable)        │
└────────────────┬──────────────────────────────────────────────────────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ Application & Service Layer (FastAPI Backend :8000 & React Dashboard :3000)               │
│  ├─ 6. Storage Layer (SQLite): telemetry.db, baseline.db, drift.db, events.db, results.db │
│  ├─ 7. Backend API Layer: /api/telemetry, /api/drift, /api/history, /api/events, /baseline│
│  ├─ 8. Frontend Layer: Overview, Drift Analysis, Security Events, Baseline Control        │
│  └─ 9. User / Admin: Live Attack Generator, Qiskit Aer Validation, Ablation Benchmarks    │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 📐 Mathematical Formulation

### 1. Classical Statistical Module (Block 5)
- **Jensen-Shannon Divergence (JSD)**:  
  $$M = \frac{1}{2}(P + Q)$$  
  $$\text{JSD}(P \parallel Q) = \frac{1}{2} D_{KL}(P \parallel M) + \frac{1}{2} D_{KL}(Q \parallel M)$$  
  Normalized into $[0, 1]$ via division by $\ln 2$.
- **Wasserstein Distance ($W_1$)**:  
  $$W_1(u, v) = \int_0^1 |F_u^{-1}(t) - F_v^{-1}(t)| dt$$  
  Measures the minimum work to morph the reference distribution into the current distribution.
- **Z-Score Thresholds**:  
  $$Z_d = \frac{|\mu_{curr, d} - \mu_{ref, d}|}{\sigma_{ref, d} + \epsilon}$$  
  Signals rapid shifts when $Z_{\max} > 2.5$.
- **Kullback-Leibler (KL) & PSI**:  
  $$D_{KL}(P \parallel Q) = \sum P_i \ln\left(\frac{P_i + \epsilon}{Q_i + \epsilon}\right), \quad \text{PSI} = \sum (P_i - Q_i) \ln\left(\frac{P_i + \epsilon}{Q_i + \epsilon}\right)$$

### 2. Quantum Information Module (Block 5)
- **Sigmoid Angle Encoding**:  
  $$\theta = \pi \cdot \frac{1}{1 + e^{-\text{mean}(\mathbf{x})}} \in [0, \pi]$$
- **Single-Qubit State Vector**:  
  $$|\psi(\theta)\rangle = \cos(\theta/2)|0\rangle + \sin(\theta/2)|1\rangle$$
- **Density Matrix & Hermiticity Validation**:  
  $$\rho = |\psi\rangle\langle\psi| = \begin{pmatrix} \cos^2(\theta/2) & \cos(\theta/2)\sin(\theta/2) \\ \cos(\theta/2)\sin(\theta/2) & \sin^2(\theta/2) \end{pmatrix}, \quad \text{Tr}(\rho) = 1, \quad \rho^\dagger = \rho$$
- **Window Ensemble Density Matrices**:  
  $$\rho_{ref} = \frac{1}{N}\sum_{k=1}^N \rho_k^{ref}, \quad \rho_{curr} = \frac{1}{M}\sum_{j=1}^M \rho_j^{curr}$$
- **Quantum State Fidelity**:  
  $$F(\rho_1, \rho_2) = \text{Tr}(\rho_1 \rho_2) + 2\sqrt{\det(\rho_1)\det(\rho_2)}$$
- **Trace Distance**:  
  $$D_{trace}(\rho_1, \rho_2) = \frac{1}{2} \text{Tr}|\rho_1 - \rho_2| = \frac{1}{2}\sum_i |\lambda_i|$$
- **Quantum Drift Score**:  
  $$D_{quantum} = 0.6(1 - F) + 0.4(D_{trace})$$

### 3. Hybrid Score Fusion
$$S_{hybrid} = \alpha \cdot S_{classical} + \beta \cdot D_{quantum} \quad (\alpha + \beta = 1.0)$$  
Concept drift is confirmed when $S_{hybrid} > \tau$ (default threshold: $0.35$).

---

## 📊 Feature Engineering Layer: 16 Traffic Features (Block 3)

1. `request_rate`: Requests per second in sliding window.
2. `avg_response_time`: Mean HTTP latency in milliseconds.
3. `status_2xx_ratio`: Ratio of successful 2xx responses.
4. `status_4xx_ratio`: Ratio of client error 4xx responses.
5. `status_5xx_ratio`: Ratio of server error 5xx responses.
6. `failed_login_count`: Count of failed login attempts in window.
7. `failed_login_rate`: Failed logins divided by total requests.
8. `unique_ips`: Count of distinct client IP addresses.
9. `unique_users`: Count of distinct authenticated user IDs.
10. `error_rate`: Combined error percentage ((4xx + 5xx) / total).
11. `avg_payload_size`: Mean request payload size in bytes.
12. `max_payload_size`: Peak request payload size in window.
13. `endpoint_entropy`: Shannon entropy measuring URL access distribution.
14. `login_endpoint_ratio`: Ratio of traffic targeting `/login` or `/register`.
15. `time_variance`: Inter-arrival request time variance (burstiness).
16. `post_ratio`: Ratio of mutating POST/PUT requests vs GETs.

---

## 🗄️ Storage Layer: 5 SQLite Databases (Block 6)

Stored persistently in `data/sqlite/`:
* `telemetry.db`: Raw HTTP requests and telemetry logs.
* `baseline.db`: Reference baseline distributions and mean/std vectors.
* `drift.db`: Historical measurements (classical, quantum, and hybrid scores).
* `events.db`: Detected security events, drift alerts, and severity levels.
* `results.db`: Experimental benchmark and ablation study evaluation records.

---

## 🚀 How to Run the Project

### 1. Prerequisites
- **Python**: 3.11+
- **Node.js**: v18+ & npm

### 2. Start the Backend & Target Web Application
```powershell
# From project root
python -m uvicorn backend.app.main:app --port 8000 --reload
```
* **FastAPI Backend & API Docs**: `http://localhost:8000/docs`
* **Local Web Application (Target App)**: Automatically starts on `http://localhost:8001`!

### 3. Start the React Frontend Dashboard
```powershell
cd frontend
npm run dev
```
* **Interactive Dashboard**: `http://localhost:3000`

*(Alternatively, open `http://localhost:8000` to view the built unified frontend served directly by FastAPI!)*

---

## 🖥️ React Dashboard Pages (Block 8)

1. **Overview Page**:
   * Live streaming curves ($S_{classical}$, $D_{quantum}$, $S_{hybrid}$) against threshold line.
   * 16-Feature Telemetry live grid updating in real time.
   * Real-time attack generator buttons (Normal, Brute-Force, DoS Flood, Error Storm).
2. **Drift Analysis Page**:
   * Complete metric breakdown: JSD, Wasserstein Distance ($W_1$), Z-Scores ($Z_{\max}$), Fidelity $F$, and Trace Distance.
   * Hermiticity validation badge ($\text{Tr}(\rho) = 1$, $\rho = \rho^\dagger$).
   * Interactive $\alpha$ and $\beta$ sliders for live weight tuning.
   * $2 \times 2$ heatmaps of $\rho_{ref}$ and $\rho_{curr}$.
3. **Security Events Page**:
   * Real-time table of drift alerts from `events.db` with severity (CRITICAL, HIGH, MEDIUM) and automated ML adaptation actions.
4. **Baseline & System Page**:
   * Sliding Window size selector (**5s / 10s / 30s / 60s**).
   * Baseline capture controls (Start, Freeze, Reset).
   * Status and row counts for all 5 SQLite databases.
5. **Experiments Page**:
   * Empirical Ablation Study comparing Classical Only, Quantum Only, and Hybrid 50/50 across Detection Rate, False Alarm Rate, Precision, F1 Score, and Latency.
6. **Quantum Insights Page**:
   * One-click Qiskit Aer cross-validation verifying NumPy analytical formulas against IBM Qiskit's quantum simulator.

---

## 🧪 Running Unit Tests

```powershell
python -m pytest backend/tests/
```
