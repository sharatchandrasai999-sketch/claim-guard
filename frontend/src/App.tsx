import { useEffect, useState } from "react";

type Finding = {
  rule_id: string; title: string; detail: string; severity: string;
  missing_element: string | null; policy_clause: string; policy_id: string;
  group_code: string; carc: string; rarc: string | null; line_sequence: number | null;
};
type Audit = {
  audit_id: string; claim_id: string; policy_id: string; verdict: string;
  findings: Finding[];
  justification: { text: string; source: string; model: string; citations: string[] };
  review_status: string;
};
type Policy = {
  policy_id: string; title: string; kind: string; contractor: string;
  jurisdiction: string; effective_date: string; as_of_date: string; status: string;
};

const SAMPLES: Record<string, string> = {
  "Clean lipid panel (ready)": "sample-1-clean-lipid",
  "Botox, no prior auth": "sample-2-botox-missing-auth",
  "Botox, too soon + wrong diagnosis": "sample-3-botox-too-soon",
};

async function loadSample(name: string) {
  const res = await fetch(`/samples/${name}.json`);
  if (!res.ok) throw new Error("sample not found");
  return res.text();
}

export default function App() {
  const [text, setText] = useState("");
  const [policy, setPolicy] = useState("NCD-190.23");
  const [state, setState] = useState("OH");
  const [result, setResult] = useState<Audit | null>(null);
  const [queue, setQueue] = useState<Audit[]>([]);
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  async function refresh() {
    const [q, p] = await Promise.all([
      fetch("/v1/review-queue").then((r) => r.json()),
      fetch("/v1/policies").then((r) => r.json()),
    ]);
    setQueue(q); setPolicies(p);
  }
  useEffect(() => { refresh().catch(() => undefined); }, []);

  async function runAudit() {
    setError(""); setResult(null);
    try {
      const claim = JSON.parse(text);
      claim.policy_id = policy;
      claim.patient_state = state;
      const res = await fetch("/v1/audits", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(claim),
      });
      if (!res.ok) throw new Error(await res.text());
      setResult(await res.json());
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Audit failed. Check the JSON.");
    }
  }

  async function review(id: string, decision: "approve" | "reject") {
    await fetch(`/v1/audits/${id}/review`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, reviewer: "dashboard-user", note: "" }),
    });
    await refresh();
    if (result && result.audit_id === id) setResult({ ...result, review_status: decision === "approve" ? "approved" : "rejected" });
  }

  const missing = result ? result.findings.filter((f) => f.missing_element) : [];

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 960, margin: "0 auto", padding: 24 }}>
      <h1>ClaimGuard</h1>
      <p>Audit a Medicare claim against CMS coverage rules before submission. All data here is synthetic.</p>

      <section>
        <h2>1. Pick a sample, or paste a claim</h2>
        {Object.entries(SAMPLES).map(([label, file]) => (
          <button key={file} style={{ marginRight: 8 }} onClick={async () => {
            const t = await loadSample(file);
            setText(t);
            setPolicy(file === "sample-1-clean-lipid" ? "NCD-190.23" : "L39857");
          }}>{label}</button>
        ))}
        <div style={{ marginTop: 8 }}>
          <label>Policy <select value={policy} onChange={(e) => setPolicy(e.target.value)}>
            <option value="NCD-190.23">NCD-190.23 Lipid Testing</option>
            <option value="L39857">L39857 Botulinum Toxin</option>
            <option value="L34049">L34049 Therapy (CGS)</option>
            <option value="L33631">L33631 Therapy (Wellpoint)</option>
          </select></label>{" "}
          <label>State <input value={state} onChange={(e) => setState(e.target.value.toUpperCase())} style={{ width: 48 }} /></label>
        </div>
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={12} style={{ width: "100%", marginTop: 8 }}
          placeholder="Paste a claim JSON file here, or load a sample above." />
        <br /><button onClick={runAudit}>Run audit</button>
        {error && <p style={{ color: "red" }}>{error}</p>}
      </section>

      {result && (
        <section>
          <h2>2. Verdict: {result.verdict}</h2>
          <p>Claim {result.claim_id} under {result.policy_id}. Review status: {result.review_status}.</p>
          <h3>Findings ({result.findings.length})</h3>
          {result.findings.length === 0 && <p>No findings. Ready to submit.</p>}
          <table border={1} cellPadding={6} style={{ borderCollapse: "collapse", width: "100%" }}>
            <thead><tr><th>Rule</th><th>Finding</th><th>Would-be denial</th><th>Missing</th></tr></thead>
            <tbody>{result.findings.map((f, i) => (
              <tr key={i}><td>{f.rule_id}</td><td>{f.title}<br /><small>{f.detail}</small></td>
                <td>{f.group_code}-{f.carc}{f.rarc ? ` / ${f.rarc}` : ""}</td><td>{f.missing_element || "-"}</td></tr>
            ))}</tbody>
          </table>
          <h3>Missing documentation checklist</h3>
          {missing.length === 0 ? <p>Nothing missing.</p> : (
            <ul>{missing.map((f, i) => <li key={i}>{f.missing_element} ({f.rule_id})</li>)}</ul>
          )}
          <h3>Justification draft</h3>
          <pre style={{ whiteSpace: "pre-wrap", background: "#f4f4f4", padding: 12 }}>{result.justification.text}</pre>
          <button onClick={async () => { await navigator.clipboard.writeText(result.justification.text); setCopied(true); }}>
            {copied ? "Copied" : "Copy justification"}
          </button>
        </section>
      )}

      <section>
        <h2>3. Review queue ({queue.length})</h2>
        {queue.length === 0 && <p>Nothing waiting for a human.</p>}
        <ul>{queue.map((a) => (
          <li key={a.audit_id}>{a.claim_id} {a.verdict} ({a.findings.length} findings)
            {" "}<button onClick={() => review(a.audit_id, "approve")}>Approve</button>
            {" "}<button onClick={() => review(a.audit_id, "reject")}>Reject</button></li>
        ))}</ul>
      </section>

      <section>
        <h2>4. Policy pack</h2>
        <ul>{policies.map((p) => (
          <li key={p.policy_id}><strong>{p.policy_id}</strong> {p.title} {p.contractor} {p.jurisdiction}
            {" "}effective {p.effective_date}, as of {p.as_of_date} [{p.status}]</li>
        ))}</ul>
      </section>
    </main>
  );
}
