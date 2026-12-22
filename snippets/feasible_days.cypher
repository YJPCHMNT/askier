// Excerpt from askier/film_graph.py (unchanged).
// "On which days can these scenes be shot, and if not, who or what blocks them?"
// One query walks actor -> character -> scene -> place -> day. Voice-over roles do not block a day.
// $project keeps films apart: every node carries the project id.
MATCH (s:Scene {project: $project}) WHERE s.id IN $ids
OPTIONAL MATCH (s)-[:TAKES_PLACE_IN]->(p:Place)
MATCH (d:Day {project: $project})
OPTIONAL MATCH (a:Person)-[:PLAYS]->(c:Character)-[r:APPEARS_IN]->(s) WHERE NOT r.voice
WITH s, p, d, collect(DISTINCT {name: a.name, role: c.name,
                                free: EXISTS { (a)-[:AVAILABLE_ON]->(d) }}) AS cast
RETURN s.id AS scene, d.date AS day, p.name AS place,
       EXISTS { (p)-[:AVAILABLE_ON]->(d) } AS place_free,
       [x IN cast WHERE x.name IS NOT NULL AND NOT x.free | x.name + ' (' + x.role + ')'] AS missing
ORDER BY s.nr, d.date
