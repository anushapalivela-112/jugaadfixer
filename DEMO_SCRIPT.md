# JugaadFixer — 2:45 Demo Video Script (Under 2:55 Limit)

**Setup before hitting record:**
- Open `frontend/index.html` in Chrome DevTools at **390×844** mobile viewport (or your live AWS Amplify URL).
- Open `architecture_diagram.svg` in a second browser tab.
- Keep it one take — don't worry about perfection!

---

**[0:00 – 0:45] Problem Hook (45s)**
> "In Indian households, when a washing machine stops draining or a wall socket starts sparking, most people either guess at a risky YouTube DIY or wait hours calling random repair shops. General chatbots sometimes give dangerous step-by-step advice for high-voltage faults. That's why I built **JugaadFixer** — a safety-first appliance triage web app built on AWS that knows when to guide a safe DIY fix and when to hit the brakes and route you to a local technician."

**[0:45 – 1:45] Live Safe DIY Scan (60s)**
- Action: Tap **"Safe: Drain filter"** quick chip (or upload any appliance photo) → tap **Run Safety Triage**.
- Talk track:
> "First, let's test a safe fault: a clogged washing machine drain filter. Our Strands Agent runs `assess_hazard_risk()` and `lookup_part_pricing()`, confirming this is **LOW** risk. Because it's safe, JugaadFixer shows a **Green Card** with a power-off warning, checkable step-by-step DIY instructions, the likely replacement part, and an indicative INR cost of ₹250."

**[1:45 – 2:15] High-Voltage Hazard Refusal + Technician Routing (30s)**
- Action: Tap **"High Risk: Burnt MCB"** → tap **Run Safety Triage** → tap **Copy WhatsApp Summary for Repairwala**.
- Talk track:
> "Now watch what happens on a high-risk electrical fault — a burnt MCB breaker. The safety tripwire immediately flips to **HIGH**, triggers our **Red Guardrail Banner**, and **strictly blocks all DIY steps**. Instead, it calls `find_nearby_technicians()` via Amazon Location Service to surface the top 3 nearby verified electricians with a 1-tap **Copy WhatsApp Summary for Repairwala** button."

**[2:15 – 2:45] AWS Architecture Walkthrough & Close (30s)**
- Action: Switch tab to `architecture_diagram.svg`.
- Talk track:
> "Here's where each AWS service fits: the mobile-first frontend is hosted on **AWS Amplify** and sends requests to **Amazon API Gateway** and **AWS Lambda** running the **Strands Agents** SDK. Multimodal analysis runs on **Amazon Bedrock**, high-risk routing uses **Amazon Location Service**, and every diagnosis and safety refusal is logged to **Amazon DynamoDB**. Thanks for watching JugaadFixer!"
