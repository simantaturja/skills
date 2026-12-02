package com.example.e2e; // adjust

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/**
 * Named steps for E2E tests. On failure, writes a report naming the failed step with
 * the evidence collected so far, then rethrows with a one-line summary.
 *
 * Usage:
 *   var steps = new E2ESteps("checkout", this::evidence);
 *   String cartId = steps.step("create cart", () -> api.createCart());
 *   steps.step("place order", () -> api.placeOrder(cartId));
 */
public final class E2ESteps {

    private final String flow;
    private final Supplier<String> evidence; // e.g. last request/response + app log lines for the request id
    private final List<String> passed = new ArrayList<>();

    public E2ESteps(String flow, Supplier<String> evidence) {
        this.flow = flow;
        this.evidence = evidence;
    }

    public <T> T step(String name, ThrowingSupplier<T> action) {
        try {
            T result = action.get();
            passed.add(name);
            return result;
        } catch (Throwable failure) {
            String report = report(name, failure);
            writeReport(name, report);
            throw new AssertionError(
                "E2E flow '" + flow + "' failed at step '" + name + "' after " + passed + ": " + failure.getMessage()
                    + System.lineSeparator() + "Report: target/e2e-reports/" + flow, failure);
        }
    }

    public void step(String name, ThrowingRunnable action) {
        step(name, () -> { action.run(); return null; });
    }

    private String report(String failedStep, Throwable failure) {
        StringBuilder sb = new StringBuilder();
        sb.append("# E2E failure: ").append(flow).append("\n\n");
        sb.append("Passed steps: ").append(passed).append("\n");
        sb.append("Failed step: ").append(failedStep).append("\n\n");
        sb.append("## Error\n").append(failure).append("\n\n");
        String ev;
        try { ev = evidence.get(); } catch (RuntimeException e) { ev = "(evidence collection failed: " + e + ")"; }
        sb.append("## Evidence\n").append(ev).append("\n");
        return sb.toString();
    }

    private void writeReport(String failedStep, String report) {
        try {
            Path dir = Path.of("target", "e2e-reports", flow);
            Files.createDirectories(dir);
            Files.writeString(dir.resolve(failedStep.replaceAll("[^A-Za-z0-9-]", "_") + ".md"), report);
        } catch (IOException ignored) {
            // the assertion message still carries the summary
        }
    }

    @FunctionalInterface public interface ThrowingSupplier<T> { T get() throws Exception; }
    @FunctionalInterface public interface ThrowingRunnable { void run() throws Exception; }
}
