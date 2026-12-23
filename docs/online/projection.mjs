// Isolated financial projection. Never writes to the demo state or calls a provider.
import { PRICES } from "./engine.mjs";

export function calculateProjection(budgetCents, volume, svmPercent) {
  const integers = [budgetCents, volume, svmPercent].every(Number.isSafeInteger);
  if (!integers || budgetCents < 0 || budgetCents > 100000000 ||
      volume < 0 || volume > 1000000 || svmPercent < 0 || svmPercent > 100) {
    throw new RangeError("Informe valores inteiros nos limites do simulador.");
  }
  const svmCount = Math.round(volume * svmPercent / 100);
  const logisticCount = volume - svmCount;
  const costMicros = svmCount * PRICES.svm + logisticCount * PRICES.logistica;
  const remainingMicros = budgetCents * 10000 - costMicros;
  const utilization = budgetCents === 0 ? null : costMicros / (budgetCents * 10000) * 100;
  const threshold = utilization === null ? null : [100,90,80,50].find(t => utilization >= t) ?? 0;
  return { svmCount, logisticCount, costMicros, remainingMicros, utilization, threshold };
}
