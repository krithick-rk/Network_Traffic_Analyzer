# NIDS Frontend Dashboard

A sophisticated React Single-Page Application (SPA) designed exclusively for real-time security operations center (SOC) monitoring and traffic visualization. Built using Vite, TailwindCSS, Recharts, and D3.js.

## 📁 Repository Structure

```text
/frontend
├── public/              # Static assets and index.html
├── src/
│   ├── components/      # Reusable UI Elements (Header, Sidebar, ExplainModal)
│   ├── layouts/         # High-level layouts handling Outlet routing
│   ├── pages/           # Dedicated route views (Dashboard, LiveTraffic, Alerts, Visualizations)
│   ├── services/        # Centralized HTTP instances connecting to the backend
│   ├── utils/           # Helper scripts (e.g. Traffic Simulator mock-engine)
│   ├── App.jsx          # React Router definition mapping
│   └── main.jsx         # App mounting point
├── Dockerfile           # Nginx production build definition
├── index.html           # HTML template
├── package.json         # NPM Modules and Dependency versions
├── tailwind.config.js   # Embedded cybersecurity aesthetic theme tokens
└── vite.config.js       # Local development server and bundler config
```

## 🚀 Setup & Execution

### Prerequisites
* Node.js v18+ 
* Backend FastAPI server running and accessible

### Configuration
1. Ensure the root `../.env` has `VITE_API_URL` pointing to the backend (or set it in a `.env` file within this `/frontend` directory).
   ```env
   VITE_API_URL=http://localhost:8000
   ```

### Running Locally
```bash
npm install
npm run dev
```
Navigate to http://localhost:5173 to access the dashboard.

## 🖥 Core Pages

### Dashboard (`/`)
An operational overview. Showcases crucial status cards indicating active connections, anomalous packet velocity (packets-per-minute), and immediate attack distributions.

### Live Traffic (`/traffic`)
A continuous feed representing incoming raw network data mapping dynamically against the AI engine. Every row signifies a network interaction alongside the evaluated `Anomaly Score` and an overarching `Risk Status`.

### Alerts (`/alerts`)
Exclusivity filters display only the subset of the real-time stream that the `ModelManager` definitively deemed anomalous or malicious. Alerts hold their `confidence-interval` parameters to give SOC engineers trust in the decision. Clicking on any alert launches the **ExplainModal**.

### Visualizations (`/visualizations`)
Rich, GPU-accelerated graphics illustrating traffic states over extensive time windows.
* **Recharts Multiline Graph**: Traffic volume overlaid against detected anomaly velocities.
* **D3.js Grid Heatmap**: Isolates attack patterns by `Hour × Day` to establish temporal trends.

## 🔍 Model Explainability Simulator
If the backend becomes unreachable during development, the frontend falls back onto a localized `Traffic Simulator` engine replicating the KDD 99/CIC-IDS 2017 packet structures. The frontend attempts to reconstruct SHAP-like reasonings for demonstration purposes.

To guarantee accurate Machine Learning insights, ensure the backend API successfully boots the full models.
