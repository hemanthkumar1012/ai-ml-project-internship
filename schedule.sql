SELECT tech, slot::text, visit, status
FROM schedule JOIN visits ON visits.id = schedule.visit
WHERE day = (now() AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY tech, slot;
