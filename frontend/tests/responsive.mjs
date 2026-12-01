import { chromium } from "playwright-core";
import path from "node:path";

const BASE_URL = process.env.NEXORA_TEST_URL || "http://127.0.0.1:4173";
const ARTIFACTS_DIR = process.env.ARTIFACTS_DIR || ".";

const VIEWPORTS = [
  { name: "mobile-320", width: 320, height: 568, isMobile: true },
  { name: "mobile-375", width: 375, height: 667, isMobile: true },
  { name: "mobile-390", width: 390, height: 844, isMobile: true },
  { name: "mobile-430", width: 430, height: 932, isMobile: true },
  { name: "tablet-768", width: 768, height: 1024, isMobile: false },
  { name: "tablet-1024", width: 1024, height: 768, isMobile: false },
  { name: "laptop-1366", width: 1366, height: 768, isMobile: false },
  { name: "desktop-1440", width: 1440, height: 900, isMobile: false },
  { name: "desktop-1920", width: 1920, height: 1080, isMobile: false },
];

const browser = await chromium.launch({
  executablePath: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  headless: true,
});

const report = [];

for (const vp of VIEWPORTS) {
  const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, hasTouch: vp.isMobile });
  const page = await ctx.newPage();
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForTimeout(800);

  const overflowInitial = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));

  if (overflowInitial.scrollWidth > overflowInitial.innerWidth) {
    throw new Error(`Horizontal overflow at ${vp.name}: scrollWidth=${overflowInitial.scrollWidth} > innerWidth=${overflowInitial.innerWidth}`);
  }

  if (vp.width < 1024) {
    const menuBtn = page.getByRole("button", { name: "Abrir menú de navegación" });
    await menuBtn.click();
    await page.waitForTimeout(250);
    const bodyLocked = await page.evaluate(() => document.body.classList.contains("drawer-open"));
    if (!bodyLocked) throw new Error(`Body scroll lock missing on ${vp.name}`);

    await page.keyboard.press("Escape");
    await page.waitForTimeout(250);
    const bodyUnlocked = await page.evaluate(() => !document.body.classList.contains("drawer-open"));
    if (!bodyUnlocked) throw new Error(`Escape did not close drawer on ${vp.name}`);
  }

  for (const label of ["Dashboard Mercado", "Market Explorer", "Contratos por NIT/CC", "Oportunidades & PAA"]) {
    if (vp.width < 1024) {
      await page.getByRole("button", { name: "Abrir menú de navegación" }).click();
      await page.waitForTimeout(150);
    }
    await page.getByRole("button", { name: label }).first().click();
    await page.waitForTimeout(450);
    const ov = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
    }));
    if (ov.scrollWidth > ov.innerWidth) {
      throw new Error(`Overflow on tab '${label}' at ${vp.name}: ${ov.scrollWidth} > ${ov.innerWidth}`);
    }
  }

  if (vp.name === "mobile-390" || vp.name === "tablet-768" || vp.name === "desktop-1440") {
    if (vp.width < 1024) {
      await page.getByRole("button", { name: "Abrir menú de navegación" }).click();
      await page.waitForTimeout(150);
    }
    await page.getByRole("button", { name: "Market Discovery" }).first().click();
    await page.waitForTimeout(1500);
    const shotPath = path.join(ARTIFACTS_DIR, `nexora_${vp.name}.png`);
    await page.screenshot({ path: shotPath, fullPage: false });
  }

  report.push({ viewport: `${vp.width}x${vp.height}`, status: "PASS", overflow: false });
  await ctx.close();
}

await browser.close();
console.log("PLAYWRIGHT_RESPONSIVE_REPORT:", JSON.stringify(report));
