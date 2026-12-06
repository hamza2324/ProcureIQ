import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("real PDF upload, evidence, reconciliation, offline investigation, review and report", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("http://127.0.0.1:5173/ProcureIQ/#/app");
  await page
    .getByLabel("Workspace access key")
    .fill(
      readFileSync(resolve("../../data/browser-access.txt"), "utf8").trim(),
    );
  await page
    .getByRole("button", { name: "Open workspace", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: /A clearer view/ }),
  ).toBeVisible();
  await page.screenshot({
    path: "../../docs/screenshots/operations.png",
    fullPage: true,
  });
  await page.getByRole("link", { name: "Document inbox", exact: true }).click();
  const folder = resolve("../../datasets/synthetic/partial_delivery");
  await page
    .getByLabel("Upload documents")
    .setInputFiles([
      resolve(folder, "0-purchase_order.pdf"),
      resolve(folder, "1-invoice.pdf"),
      resolve(folder, "2-receipt.pdf"),
    ]);
  await expect(page.getByRole("status")).toHaveText(
    "Documents uploaded and processed.",
    { timeout: 30000 },
  );
  await page
    .getByRole("button", { name: "INV-partial_delivery", exact: true })
    .click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect
    .poll(() =>
      page.locator("canvas").evaluate((c: HTMLCanvasElement) => c.width),
    )
    .toBeGreaterThan(300);
  await page
    .getByRole("button", { name: "50000", exact: true })
    .first()
    .click();
  await page.screenshot({
    path: "../../docs/screenshots/evidence.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Close evidence" }).click();
  for (const box of await page.getByRole("checkbox").all()) await box.check();
  await page.getByRole("button", { name: "Reconcile selected (3)" }).click();
  await expect(page.getByRole("status")).toContainText("Reconciliation saved");
  await page.getByRole("link", { name: "Reconciliation", exact: true }).click();
  await expect(
    page.getByRole("cell", { name: "PKR 2500.00", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "5", exact: true }),
  ).toBeVisible();
  await page.screenshot({
    path: "../../docs/screenshots/reconciliation.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Investigate exception" }).click();
  await expect(
    page.getByText("LangGraph · deterministic offline · no LLM"),
  ).toBeVisible();
  await page.locator("summary").click();
  await page
    .getByLabel("Review note")
    .fill("Request evidence of remaining five delivered valves.");
  await page
    .getByRole("button", { name: "request evidence", exact: true })
    .click();
  await expect(page.getByRole("status")).toContainText("Review recorded");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "JSON report" }).click();
  expect((await download).suggestedFilename()).toMatch(/^case-.+\.json$/);
  await page.getByRole("link", { name: "Audit history" }).click();
  await expect(page.getByText("case.reviewed", { exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test("mobile landing page fits viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://127.0.0.1:5173/ProcureIQ/");
  await expect(
    page.getByRole("heading", { name: /Every document understood/ }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.screenshot({
    path: "../../docs/screenshots/mobile.png",
    fullPage: true,
  });
});

test("recorded demo works without backend access", async ({ page }) => {
  await page.route("**/api/v1/**", (route) => route.abort());
  await page.goto("http://127.0.0.1:5173/ProcureIQ/");
  await page
    .getByRole("button", { name: "Explore recorded synthetic case" })
    .click();
  await expect(
    page.getByText("Recorded synthetic case | no backend", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "PKR 2500.00", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Investigate exception" }),
  ).toBeDisabled();
});
