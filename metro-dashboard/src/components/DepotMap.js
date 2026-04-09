const BAYS = [1, 2, 3];

const BG = { SERVICE: "#28a745", STANDBY: "#ffc107", IBL: "#dc3545", EMPTY: "#e9ecef" };
const FG = { SERVICE: "#fff",    STANDBY: "#333",    IBL: "#fff",    EMPTY: "#aaa" };

export default function DepotMap({ depot }) {
  const lookup = {};
  depot.forEach(d => { lookup[`${d.depot}-T${d.track}_B${d.bay}`] = d; });

  const depots = [
    { name: "DepotA", label: "DepotA (Muttom)",         tracks: [1,2,3,4,5] },
    { name: "DepotB", label: "DepotB (Thiruvankulam)",  tracks: [1,2,3,4] },
  ];

  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 20,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>
      <h3 style={{ margin: "0 0 4px", fontSize: 15 }}>Depot Stabling Layout</h3>
      <p style={{ margin: "0 0 16px", fontSize: 12, color: "#666" }}>
        ENTRY to T1...T5 · Bays B1–B3 · Hover for hops · IBL = Inspection Bay Line
      </p>

      <div style={{ display: "flex", gap: 32, flexWrap: "wrap" }}>
      {depots.map(dep => (
        <div key={dep.name}>
          <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 8, color: "#1a1a2e" }}>
            {dep.label}
          </div>
          <div style={{ display: "grid", gridTemplateColumns: `50px repeat(${dep.tracks.length}, 1fr)`, gap: 5 }}>
            <div />
            {dep.tracks.map(t => (
              <div key={t} style={{ textAlign: "center", fontWeight: 700, fontSize: 12,
                                     background: "#1a1a2e", color: "#fff",
                                     borderRadius: 5, padding: "5px 0" }}>
                T{t}
              </div>
            ))}
            {BAYS.map(b => (
              <>
                <div key={`lbl-${b}`} style={{ display: "flex", alignItems: "center",
                                                fontWeight: 600, fontSize: 12, color: "#555" }}>B{b}</div>
                {dep.tracks.map(t => {
                  const key  = `${dep.name}-T${t}_B${b}`;
                  const slot = lookup[key];
                  const type = slot ? slot.final_decision : "EMPTY";
                  return (
                    <div key={key}
                         title={slot ? `${slot.train_code} | ${slot.shunting_hops} hops | ${slot.final_decision}` : "Empty"}
                         style={{
                           background: BG[type], color: FG[type],
                           borderRadius: 5, padding: "8px 3px", textAlign: "center",
                           fontSize: 10, fontWeight: 600, cursor: slot ? "pointer" : "default",
                           transition: "opacity 0.15s", minWidth: 52,
                         }}
                         onMouseEnter={e => e.currentTarget.style.opacity = "0.75"}
                         onMouseLeave={e => e.currentTarget.style.opacity = "1"}>
                      {slot ? (
                        <><div>{slot.train_code}</div><div style={{ opacity: 0.8 }}>{slot.shunting_hops}h</div></>
                      ) : "—"}
                    </div>
                  );
                })}
              </>
            ))}
          </div>
        </div>
      ))}
      </div>

      <div style={{ display: "flex", gap: 16, marginTop: 16, fontSize: 12 }}>
        {["SERVICE", "STANDBY", "IBL"].map(d => (
          <span key={d} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ width: 14, height: 14, borderRadius: 3,
                           background: BG[d], display: "inline-block" }} />
            {d === "IBL" ? "IBL (Inspection Bay)" : d}
          </span>
        ))}
        <span style={{ color: "#888" }}>· hover for hops</span>
      </div>
    </div>
  );
}
