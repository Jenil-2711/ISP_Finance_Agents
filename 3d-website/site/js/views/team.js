/* Team and resources (guideline 6): who built it, the course, the repository, the slides and the one-pager, the contact emails and the QR space. */
(function (root) {
  'use strict';
  root.TeamView = function create(env) {
    function show() {
      env.show(`<p class="muted small" style="letter-spacing:.2em;text-transform:uppercase">Team and resources</p>
        <h1>Team LoanPilot</h1>
        <p class="lead">Built for <strong>Reimagining Finance with Agentic AI</strong> at Ahmedabad University, taught by Professor Arun Gupta. Shown at the Expo on Thursday 24 December 2026.</p>
        <div class="people">
          <div class="person"><span class="mono" aria-hidden="true">JC</span><div><h3>Jenil Charadva</h3><p class="small"><a href="https://github.com/Jenil-2711" target="_blank" rel="noopener noreferrer">github.com/Jenil-2711</a><br><a href="mailto:jenilchardva11@gmail.com">jenilchardva11@gmail.com</a></p></div></div>
          <div class="person"><span class="mono" aria-hidden="true">JP</span><div><h3>Jay Patel</h3><p class="small"><a href="https://github.com/JaY03100" target="_blank" rel="noopener noreferrer">github.com/JaY03100</a><br><a href="mailto:jay.p.11@ahduni.edu.in">jay.p.11@ahduni.edu.in</a></p></div></div>
        </div>
        <h2>Resources</h2>
        <div class="res">
          <a href="https://github.com/Jenil-2711/ISP_Finance_Agents" target="_blank" rel="noopener noreferrer"><b>The repository</b><span>github.com/Jenil-2711/ISP_Finance_Agents: the code, the tests, the data and every decision</span></a>
          <a href="files/LoanPilot_Expo_Presentation.pdf" target="_blank" rel="noopener"><b>The slides</b><span>The Expo presentation (PDF)</span></a>
          <a href="files/LoanPilot-one-pager.pdf" target="_blank" rel="noopener"><b>The one-pager</b><span>LoanPilot on one page (PDF)</span></a>
          <a href="#/how"><b>How it works</b><span>The agents, the tools and where you decide</span></a>
        </div>
        <div class="two" style="margin-top:22px;align-items:center">
          <div class="panel"><h2>Contact</h2><p>Jenil Charadva: <a href="mailto:jenilchardva11@gmail.com">jenilchardva11@gmail.com</a></p><p>Jay Patel: <a href="mailto:jay.p.11@ahduni.edu.in">jay.p.11@ahduni.edu.in</a></p>
            <p class="muted small">We are happy to talk about the project. Please do not send real loan papers or account details.</p></div>
          <div style="display:grid;place-items:center"><div class="qr" id="qr">Scan for this site<br><span class="small">(QR code to be added)</span></div></div>
        </div>`);
    }
    return { show };
  };
})(window);
