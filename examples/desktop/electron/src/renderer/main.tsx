import React from "react";
import { createRoot } from "react-dom/client";
import { Stock } from "./features/inventory";
import "./stock.css";

createRoot(document.getElementById("root")!).render(<Stock />);
