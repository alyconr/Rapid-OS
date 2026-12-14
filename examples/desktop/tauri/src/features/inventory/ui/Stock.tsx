import React, { useEffect, useState } from "react";
import { checkBridge, remaining } from "../state/reservation";

export function Stock() {
  const [value, setValue] = useState("0");
  const [status, setStatus] = useState("12 available");
  useEffect(() => { void checkBridge().catch(() => setStatus("Bridge unavailable")); }, []);
  return <form onSubmit={async e => {
    e.preventDefault();
    try { setStatus(`${await remaining(Number(value))} available`); }
    catch { setStatus("Enter a whole number between 0 and 12"); }
  }}>
    <small>WAREHOUSE A   /   12 ON HAND</small>
    <h1>Reserve stock</h1>
    <label>Quantity<input type="number" required min="0" max="12" value={value}
      onChange={e => setValue(e.target.value)} /></label>
    <button>Preview reservation</button>
    <output>{status}</output>
  </form>;
}
