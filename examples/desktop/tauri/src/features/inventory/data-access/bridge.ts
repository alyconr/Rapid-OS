import { invoke } from "@tauri-apps/api/core";
export const preview = (quantity: number) => invoke<number>("preview", { quantity });
export const ready = () => invoke("ready");
