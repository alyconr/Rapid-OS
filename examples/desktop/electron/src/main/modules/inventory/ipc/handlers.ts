import { ipcMain, type IpcMainInvokeEvent, type BrowserWindow } from "electron";
import { preview } from "../application/preview";

export function register(window: BrowserWindow, url: string, ready: () => void) {
  function check(event: IpcMainInvokeEvent) {
    if (event.senderFrame !== window.webContents.mainFrame || event.senderFrame.url !== url)
      throw new Error("Untrusted frame");
  }
  ipcMain.handle("stock:preview", (event, quantity: unknown) => {
    check(event);
    return preview(quantity);
  });
  ipcMain.handle("stock:ready", event => {
    check(event);
    ready();
  });
}
