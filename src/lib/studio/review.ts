import type { ReviewRecord, ReviewRole } from "./types.ts";

export const REVIEW_ROLES = ["review_falsifier", "review_attack_validator"] as const;

export function isReviewRole(value: string): value is ReviewRole {
  return value === "review_falsifier" || value === "review_attack_validator";
}

/** Both distinct review roles must have recorded PASS, and neither may have recorded anything else. */
export function canVerify(reviews: ReviewRecord[]): boolean {
  const seen: Record<ReviewRole, string[]> = {
    review_falsifier: [],
    review_attack_validator: [],
  };
  for (const review of reviews) {
    if (!isReviewRole(review.role)) return false;
    if (review.result !== "PASS") return false;
    seen[review.role].push(review.result);
  }
  return (Object.values(seen) as string[][]).every(
    (values) => values.length > 0 && values.every((value) => value === "PASS"),
  );
}
