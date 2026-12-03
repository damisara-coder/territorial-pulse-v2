import { presentPriority } from "../../lib/indicatorCatalog";
import { Badge } from "../ui/Badge";

export function PriorityBadge({ priority }: { priority: string | null | undefined }) {
  const { label, tone } = presentPriority(priority);
  return <Badge tone={tone}>{label}</Badge>;
}
