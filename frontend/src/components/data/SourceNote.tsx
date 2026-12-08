import { formatDate } from "../../lib/format";
import type { Meta } from "../../types/contracts";

/** Note de provenance : période, date de production des données et des analyses. */
export function SourceNote({ meta }: { meta: Meta }) {
  const dataDate = formatDate(meta.territorial_data.generated_at);
  const analyticsDate = formatDate(meta.analytics.generated_at);
  return (
    <span>
      {meta.period && <>Période {meta.period}. </>}
      Données produites le {dataDate ?? "date non déclarée"}
      {meta.analytics.available && <>, analyses le {analyticsDate ?? "date non déclarée"}</>}.
    </span>
  );
}
