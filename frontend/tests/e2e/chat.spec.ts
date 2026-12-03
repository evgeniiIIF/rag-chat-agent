import { expect, test } from "@playwright/test";

test("blocks empty input and shows an answer with steps", async ({ page }) => {
  await page.route("**/api/session/history*", (route) => {
    const sessionId = new URL(route.request().url()).searchParams.get("session_id") ?? "session-1";
    return route.fulfill({ json: { session_id: sessionId, messages: [] } });
  });
  await page.route("**/api/chat", (route) =>
    route.fulfill({
      json: {
        answer: "С 2017 года.",
        steps: ["Нашёл фрагмент", "Сформировал ответ"],
      },
    }),
  );

  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Assistant" })).toBeVisible();
  const send = page.getByRole("button", { name: "Отправить" });
  await expect(send).toBeDisabled();

  await page.getByPlaceholder("Задайте вопрос...").fill("С какого года?");
  await expect(send).toBeEnabled();
  await send.click();

  await expect(page.getByText("С 2017 года.")).toBeVisible();
  await expect(page.getByText("Шаги (2)")).toBeVisible();

  await page.getByText("Шаги (2)").click();
  await expect(page.getByText("Нашёл фрагмент")).toBeVisible();
  await expect(page.getByText("Сформировал ответ")).toBeVisible();
});
