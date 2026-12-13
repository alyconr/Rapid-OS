import { app, BrowserWindow } from "electron";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { register } from "./modules/inventory";

app.whenReady().then(async () => {
  const win = new BrowserWindow({
    width: 590, height: 540,
    webPreferences: {
      sandbox: true, nodeIntegration: false, contextIsolation: true,
      preload: join(__dirname, "preload.cjs"),
    },
  });
  const url = pathToFileURL(join(__dirname, "index.html")).href;
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", event => event.preventDefault());
  register(win, url, () => {
    if (process.argv.includes("--rapid-smoke"))
      process.stdout.write("RAPID_DESKTOP_READY\n", () => app.quit());
  });
  await win.loadURL(url);
});
app.on("window-all-closed", () => app.quit());
