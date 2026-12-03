import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ChatSteps } from "@/components/ChatSteps";

describe("ChatSteps", () => {
  it("shows the step count and expands steps on demand", () => {
    render(<ChatSteps steps={["Нашёл фрагмент", "Сформировал ответ"]} />);

    const summary = screen.getByText("Шаги (2)");
    expect(summary).toBeInTheDocument();

    fireEvent.click(summary);

    expect(screen.getByText("Нашёл фрагмент")).toBeVisible();
    expect(screen.getByText("Сформировал ответ")).toBeVisible();
  });

  it("renders nothing for an empty step list", () => {
    const { container } = render(<ChatSteps steps={[]} />);

    expect(container).toBeEmptyDOMElement();
  });
});
