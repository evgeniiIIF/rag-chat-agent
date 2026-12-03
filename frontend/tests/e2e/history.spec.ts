import { expect, test } from "@playwright/test";

test("restores history with steps after reload and clears it on a new chat", async ({ page }) => {
  let oldSession = "";
  let resetCalled = false;
  const history = [
    { role: "user", content: "Исторический вопрос", steps: [] },
    { role: "assistant", content: "Исторический ответ", steps: ["Нашёл фрагмент"] },
  ];

  await page.route("**/api/session/history*", (route) => {
    const sessionId = new URL(route.request().url()).searchParams.get("session_id") ?? "";
    if (oldSession === "") oldSession = sessionId;
    const messages = sessionId === oldSession ? history : [];
    return route.fulfill({ json: { session_id: sessionId, messages } });
  });
  await page.route("**/api/session/reset*", (route) => {
    resetCalled = true;
    return route.fulfill({ json: { status: "ok" } });
  });

  await page.goto("/");

  await expect(page.getByText("Исторический вопрос")).toBeVisible();
  await expect(page.getByText("Исторический ответ")).toBeVisible();
  await expect(page.getByText("Шаги (1)")).toBeVisible();

  await page.reload();

  await expect(page.getByText("Исторический ответ")).toBeVisible();
  await expect(page.getByText("Шаги (1)")).toBeVisible();

  await page.getByRole("button", { name: "Новый чат" }).click();

  await expect(page.getByText("Задайте вопрос")).toBeVisible();
  expect(resetCalled).toBe(true);
});
