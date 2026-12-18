-- name: summary
-- Each row is a submitted application. OA means online assessment.
-- A rejection also counts as a reply. No rows means a zero response rate.
SELECT COUNT(*) AS total,
       COUNT(CASE WHEN status <> 'Applied' THEN 1 END) AS responses,
       COUNT(CASE WHEN status = 'Interview' THEN 1 END) AS interviews,
       COUNT(CASE WHEN status = 'Offer' THEN 1 END) AS offers,
       COALESCE(ROUND(100.0 * COUNT(CASE WHEN status <> 'Applied' THEN 1 END)
                       / NULLIF(COUNT(*), 0), 1), 0.0) AS response_rate
FROM applications;

-- name: by_status
-- Include empty stages so the chart always has the same five labels.
WITH stages(position, label) AS (
    VALUES (1, 'Applied'), (2, 'OA'), (3, 'Interview'), (4, 'Offer'), (5, 'Rejected')
)
SELECT stages.label, COUNT(a.id) AS total
FROM stages LEFT JOIN applications AS a ON a.status = stages.label
GROUP BY stages.position, stages.label
ORDER BY stages.position;

-- name: by_source
-- Compare channels by current responses and offers.
SELECT COALESCE(source, 'Unspecified') AS source,
       COUNT(*) AS total,
       COUNT(CASE WHEN status <> 'Applied' THEN 1 END) AS responses,
       COUNT(CASE WHEN status = 'Offer' THEN 1 END) AS offers,
       ROUND(100.0 * COUNT(CASE WHEN status <> 'Applied' THEN 1 END)
             / COUNT(*), 1) AS response_rate
FROM applications
GROUP BY source
ORDER BY total DESC, source;
