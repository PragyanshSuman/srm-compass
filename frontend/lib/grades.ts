// SRM 10-point grading. Used by the SGPA what-if calculator.
export const GRADES: { label: string; points: number }[] = [
  { label: "O", points: 10 },
  { label: "A+", points: 9 },
  { label: "A", points: 8 },
  { label: "B+", points: 7 },
  { label: "B", points: 6 },
  { label: "C", points: 5 },
  { label: "P", points: 4 },
  { label: "F / Ab", points: 0 },
];

export const gradePoint = (label: string) => GRADES.find((g) => g.label === label)?.points ?? null;

/** Weighted SGPA over courses that have a grade selected. */
export function sgpa(rows: { credit: number; grade: string | null }[]) {
  let credits = 0;
  let weighted = 0;
  for (const r of rows) {
    const gp = r.grade ? gradePoint(r.grade) : null;
    if (gp === null || !r.credit) continue;
    credits += r.credit;
    weighted += r.credit * gp;
  }
  return { sgpa: credits ? weighted / credits : 0, credits };
}

export const gradeColor = (label: string | null) => {
  const p = label ? gradePoint(label) : null;
  if (p === null) return "var(--txt-dim)";
  return p >= 9 ? "#22c55e" : p >= 7 ? "#60a5fa" : p >= 5 ? "#f59e0b" : "#ef4444";
};
