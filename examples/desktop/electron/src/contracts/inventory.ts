export interface InventoryBridge {
  preview(quantity: number): Promise<number>;
  ready(): Promise<void>;
}
