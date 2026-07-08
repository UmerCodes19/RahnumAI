# 🌟 RahnumAI

> **An AI-powered, next-generation Learning Management System (LMS) and Academic Portal designed to elevate the educational journey through immersive UI aesthetics and intelligent student assistance.**

---

## 📖 Table of Contents
1. [Introduction](#-introduction)
2. [Key Features](#-key-features)
3. [Visual Design System](#-visual-design-system)
4. [Tech Stack](#-tech-stack)
5. [Architecture & Folder Structure](#-architecture--folder-structure)
6. [API Integration (Mock vs. Real)](#-api-integration-mock-vs-real)
7. [Installation & Setup](#-installation--setup)
8. [Project Team & Contributors](#-project-team--contributors)

---

## 🚀 Introduction

**RahnumAI** is a state-of-the-art educational portal and intelligent learning assistant. By leveraging modern machine learning principles and an immersive, role-based user interface, RahnumAI bridges the gap between traditional learning management systems and modern student-centric environments. 

The application offers dedicated, secure, and tailored dashboard experiences for **Students**, **Faculty**, and **Administrators**, powered by automated academic generators and analytics engines.

---

## ✨ Key Features

### 🧠 1. AI Academic Engine
* **Grade Predictor & Risk Analytics:** Uses student performance histories, course stats, and well-being indicators to forecast academic grades and flag learning risks (low, medium, high) with confidence percentages.
* **Automated Paper Generator:** Empower faculty to customize examination structures. Set difficulty levels (Easy, Medium, Hard), duration, total marks, and partition sections (MCQs or descriptive) to generate balanced papers instantly.
* **Personalized Learning Journeys:** Features an adaptive learning journey path showing modules, duration, and prerequisites. It tracks completion rates and incorporates an interactive AI tutor.

### 👥 2. Role-Based Dashboards

#### 🎓 Student Portal
* **Student Home:** An overview of upcoming deadlines, progress meters, and personalized recommendations.
* **Course Hub & Attendance:** Check enrolled courses, syllabus progress, and real-time attendance trackers.
* **Assignments & Quizzes:** View, take, and submit assignments and quizzes directly from the dashboard.
* **Gamified Leaderboard:** Fosters healthy competition with a gamified student leaderboard ranking.
* **Task Board:** A visual Kanban-style board (Trello-like) for organizing tasks, studies, and personal schedules.

#### 👩‍🏫 Faculty Portal
* **Faculty Dashboard:** Provides key indicators of overall class performance.
* **Attendance Management:** Allows faculty to easily record, edit, and track student attendance histories.
* **Class Performance & Analytics:** Graphical distribution charts showing student performance trends, grade spreads, and student engagement analytics.

#### 🔑 Admin Portal
* **User Management:** Oversee all students, faculty members, and system users.
* **Approval Pipeline:** Streamlined review process for verifying registrations, onboarding faculty, and approving course scheduling requests.
* **Analytics Center:** Deep system logs, active course analytics, and platform utilization metrics.

### 💬 3. Social & Peer-to-Peer Hub
* **Course Chatrooms:** Subject-specific messaging rooms where students can chat with peers and ask questions in real-time.
* **Chat System:** Standard direct messaging system supporting rich interactive features.

---

## 🎨 Visual Design System

RahnumAI is engineered to impress at first glance. Rather than generic component libraries, it adopts premium dark modes, glassmorphism, and responsive modern layouts combined with advanced web aesthetics:
* **Interactive Backgrounds:** Leverages **Vanta.js**, **Three.js**, and **OGL** for organic particle flow animations (Aurora, Color Bends, Light Rays, Floating Lines) behind forms and dashboards.
* **Micro-Animations:** Fluid layout transitions and element reveals powered by **Framer Motion** and **GSAP**.
* **Modern Typography:** Styled with custom fonts and smooth gradients (e.g., orange-to-amber gradients for branding) over clean slate and zinc dark modes.

---

## 🛠 Tech Stack

| Domain | Technology / Library |
| :--- | :--- |
| **Core Framework** | React 19 (Vite Build System) |
| **Styling & Theme** | Tailwind CSS v4 (with PostCSS integration) |
| **Routing & Navigation** | React Router Dom v7 |
| **Interactive Animations** | Framer Motion, GSAP (GreenSock), Vanta.js |
| **3D Rendering** | Three.js, OGL (Minimal WebGL Library) |
| **Component Libraries** | Radix UI Themes, Material Tailwind, Flowbite React, React Bits |
| **Data Visualizations** | ApexCharts, Recharts |
| **Form Validation** | Zod |

---

## 📂 Architecture & Folder Structure

```
RahnumAI/
├── rahnumai/
│   ├── public/                      # Static assets & icons
│   ├── src/
│   │   ├── app/                     # Main app entry, routes, global styles
│   │   │   ├── App.jsx
│   │   │   ├── main.jsx
│   │   │   └── routes.jsx
│   │   ├── assets/                  # Images, fonts, SVG graphics
│   │   ├── components/
│   │   │   ├── common/              # Layout structures, theme toggle, and base UI components
│   │   │   │   ├── layout/          # Dashboard framing, header, sidebar
│   │   │   │   ├── theme/           # Theme context & toggling mechanism
│   │   │   │   └── ui/              # Buttons, cards, and canvas visual effects
│   │   │   ├── features/            # Feature-specific components
│   │   │   │   ├── ai/              # Grade predictor, learning paths, paper generator
│   │   │   │   ├── auth/            # Enhanced login templates, multi-role gateways
│   │   │   │   ├── dashboard/       # Role dashboards (Admin, Student, Faculty)
│   │   │   │   └── social/          # Direct messaging & course chatrooms
│   │   │   └── visual/              # WebGL rendering layouts (Aurora, FloatingLines, etc.)
│   │   ├── contexts/                # React Contexts (ApiContext, Global states)
│   │   ├── services/                # API controllers (ApiClient & MockApi client)
│   │   └── pages/                   # Major pages (LandingPage, NotFound)
│   ├── .env                         # Environment configurations
│   ├── tailwind.config.js           # Styling configuration
│   └── vite.config.js               # Vite environment builder
```

---

## 🔌 API Integration (Mock vs. Real)

RahnumAI uses a dual-layer service layer defined in `src/services/api.js`. In order to run the app out-of-the-box without requiring a database connection, it falls back to a comprehensive mock client:

```javascript
// Toggle mock/real client automatically
const USE_MOCK_API = !import.meta.env.VITE_API_BASE_URL || 
                     import.meta.env.VITE_USE_MOCK_API === 'true' ||
                     process.env.NODE_ENV === 'development';
```

### Configuration Environment Variables (`.env`)
To target your production database or API endpoints, update the following variables inside the `.env` file:
```env
VITE_API_BASE_URL="http://your-backend-api.com/api"
VITE_USE_MOCK_API="false"
REACT_APP_GROQ_API_KEY="your-groq-key-here"
```

---

## ⚙️ Installation & Setup

### Prerequisites
* **Node.js** (v18.0.0 or higher recommended)
* **npm** or **yarn** package manager

### Getting Started

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/UmerCodes19/RahnumAI.git
   cd RahnumAI/rahnumai
   ```

2. **Install Dependencies:**
   ```bash
   npm install
   ```

3. **Set Up Environment Variables:**
   Create a `.env` file in the root of the `rahnumai` directory and configure the variables (or keep it blank to run on fully interactive Mock API mode).

4. **Launch the Development Server:**
   ```bash
   npm run dev
   ```
   Open your browser and navigate to the local host URL shown (default: `http://localhost:5173`).

5. **Build for Production:**
   ```bash
   npm run build
   ```
   The static build files will be output to the `dist/` directory, ready to be hosted.

---

## 👥 Project Team & Contributors

This project was built and is maintained by the following team members:

| Name | Enrollment ID | Role |
| :--- | :--- | :--- |
| **Umer Hussain** | 02-131232-079 | ML / Frontend Engineer |
| **Muhammad Umer Qureshi** | 02-131232-108 | Full-Stack & UI/UX Architect |
| **Jawad Ul Hassan** | 02-131232-069 | Systems & Logic Analyst |
| **Muhammad Umer** | 02-131232-090 | Quality Assurance & Frontend Developer |

---
*Created as part of academic project reports for **Machine Learning** and **Software Construction Lab** classes at Bahria University Karachi Campus (Fall 2025, BSE-5A).*
