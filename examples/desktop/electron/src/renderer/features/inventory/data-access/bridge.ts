import type { InventoryBridge } from "../../../../contracts/inventory";
declare global { interface Window { inventory: InventoryBridge } }
export const { preview, ready } = window.inventory;
