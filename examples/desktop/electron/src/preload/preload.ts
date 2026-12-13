import { contextBridge, ipcRenderer } from "electron";
import type { InventoryBridge } from "../contracts/inventory";

const bridge: InventoryBridge = {
  preview: quantity => ipcRenderer.invoke("stock:preview", quantity),
  ready: () => ipcRenderer.invoke("stock:ready"),
};
contextBridge.exposeInMainWorld("inventory", bridge);
