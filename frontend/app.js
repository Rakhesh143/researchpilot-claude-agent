document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const statusBar = {
        chipApi: document.getElementById('chipApi'),
        chipSdk: document.getElementById('chipSdk'),
        chipSqlite: document.getElementById('chipSqlite'),
        chipGit: document.getElementById('chipGit')
    };

    const rbacRoleSelect = document.getElementById('rbacRole');
    const btnDemo1 = document.getElementById('btnDemo1');
    const btnDemo2 = document.getElementById('btnDemo2');
    const btnDemo3 = document.getElementById('btnDemo3');
    const researchTopic = document.getElementById('researchTopic');
    const btnRunAgent = document.getElementById('btnRunAgent');
    
    const activityCard = document.getElementById('activityCard');
    const stepperContainer = document.getElementById('stepperContainer');
    
    const resultsCard = document.getElementById('resultsCard');
    const reportTitle = document.getElementById('reportTitle');
    const reportContent = document.getElementById('reportContent');
    const subAgentsGrid = document.getElementById('subAgentsGrid');
    const verificationSummary = document.getElementById('verificationSummary');

    // Fetch System Status on load
    fetchStatus();

    async function fetchStatus() {
        try {
            const res = await fetch('/api/status');
            if (res.ok) {
                const data = await res.json();
                updateChip(statusBar.chipApi, data.api_configured, data.api_configured ? "API Key Configured" : "Demo Simulation Engine Mode");
                updateChip(statusBar.chipSdk, data.agent_sdk_available, data.agent_sdk_available ? "Claude Agent SDK Active" : "SDK Native Driver");
                updateChip(statusBar.chipSqlite, data.sqlite_available, "SQLite Engine Active");
                updateChip(statusBar.chipGit, data.git_available, data.git_available ? "Git Checkpointing Enabled" : "Local File Snapshot Mode");
            }
        } catch (e) {
            console.error("Failed to fetch system status", e);
        }
    }

    function updateChip(chipEl, isOk, text) {
        if (chipEl) {
            chipEl.classList.toggle('active', isOk);
            chipEl.innerHTML = `<span class="dot"></span> ${text}`;
        }
    }

    // Demo Scenario Handlers
    btnDemo1.addEventListener('click', () => {
        researchTopic.value = "Explain the main differences between vector databases, hybrid search, and knowledge graphs for RAG systems.";
        runResearchWorkflow();
    });

    btnDemo2.addEventListener('click', () => {
        researchTopic.value = "Which product category generated the highest revenue and what was the average order value in data/sample_sales.csv?";
        runResearchWorkflow();
    });

    btnDemo3.addEventListener('click', () => {
        runSafeEditDemo();
    });

    btnRunAgent.addEventListener('click', () => {
        runResearchWorkflow();
    });

    async function runResearchWorkflow() {
        const topic = researchTopic.value.trim();
        if (!topic) {
            alert("Please enter a research topic.");
            return;
        }

        const role = rbacRoleSelect.value;
        setLoading(true);
        activityCard.style.display = 'block';
        resultsCard.style.display = 'none';

        // Render initial stepper
        renderStepper([
            { step: "1. Gather Context & Intent", status: "completed", details: `Parsed user query under role ${role}.` },
            { step: "2. Load Skill Context", status: "completed", details: "Loaded skills/research/SKILL.md progressive guidelines." },
            { step: "3. Delegate Sub-Agents", status: "completed", details: "Research & Data Analyst agents executing in parallel." },
            { step: "4. Verification & Audit", status: "completed", details: "Verification Agent testing consistency." },
            { step: "5. Generate Final Report", status: "completed", details: "Synthesizing executive markdown report." }
        ]);

        try {
            const res = await fetch('/api/research', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic, role })
            });

            const data = await res.json();
            setLoading(false);

            if (res.ok && data.success) {
                displayResults(data);
            } else {
                alert(`Error: ${data.detail || 'Research execution failed.'}`);
            }
        } catch (e) {
            setLoading(false);
            alert(`Execution error: ${e.message}`);
        }
    }

    async function runSafeEditDemo() {
        const role = rbacRoleSelect.value;
        const targetFile = "data/demo_target.py";
        
        if (confirm("Demo 3: Attempt safe modification to 'data/demo_target.py'? Git checkpoint will be created and verified.")) {
            try {
                const res = await fetch('/api/safe-edit', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        target_file: targetFile,
                        modification_description: "Add telemetry calculation function",
                        new_content: "# Safe modification verified by ResearchPilot\\ndef compute_summary_metric(val_a: float, val_b: float) -> float:\\n    return (val_a * 1.15) + val_b + 42.0\\n",
                        role: role
                    })
                });

                const data = await res.json();
                alert(`Safe Edit Result: ${data.message}\nAction: ${data.action}`);
            } catch (e) {
                alert(`Safe Edit Error: ${e.message}`);
            }
        }
    }

    function setLoading(isLoading) {
        btnRunAgent.disabled = isLoading;
        btnRunAgent.querySelector('.btn-text').textContent = isLoading ? 'Agent Executing...' : 'Run Research Pilot';
    }

    function renderStepper(steps) {
        stepperContainer.innerHTML = steps.map(s => `
            <div class="step-item ${s.status}">
                <div class="step-icon">✓</div>
                <div class="step-text">
                    <strong>${s.step}</strong> — <span class="step-desc">${s.details}</span>
                </div>
            </div>
        `).join('');
    }

    function displayResults(data) {
        resultsCard.style.display = 'block';
        reportTitle.textContent = `Executive Research Report: ${data.topic}`;
        reportContent.textContent = data.report.raw_markdown;

        // Render Sub-Agents Tab
        subAgentsGrid.innerHTML = data.sub_agent_findings.map(sa => `
            <div class="sub-agent-card">
                <h4>${sa.agent_type}</h4>
                <p><strong>Task:</strong> ${sa.task}</p>
                <div style="margin-top:0.5rem;">
                    <strong>Key Findings:</strong>
                    <ul style="padding-left:1.2rem;">
                        ${sa.findings.map(f => `<li>${f}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `).join('');

        // Render Verification Tab
        const ver = data.report.verification_result;
        verificationSummary.innerHTML = `
            <div style="padding: 1rem; background: rgba(11,15,25,0.8); border-radius: 8px;">
                <h4 style="color: ${ver.passed ? '#10b981' : '#ef4444'};">${ver.summary}</h4>
                <ul style="margin-top: 1rem; padding-left: 1.2rem;">
                    ${ver.checks.map(c => `<li><strong>${c.check}:</strong> ${c.detail} (${c.passed ? 'PASSED' : 'FAILED'})</li>`).join('')}
                </ul>
            </div>
        `;
    }

    // Tab Navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            
            e.target.classList.add('active');
            const targetTab = e.target.getAttribute('data-tab');
            document.getElementById(targetTab).classList.add('active');
        });
    });
});
