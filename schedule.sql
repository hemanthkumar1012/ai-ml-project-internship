SELECT technician, to_char(slot,'HH24:MI') AS slot, visit, status, day::text
FROM schedule JOIN visits ON visits.id=schedule.visit
WHERE day=(now() AT TIME ZONE 'Asia/Kolkata')::date+1
ORDER BY technician,slot;
