SELECT cal.d, COALESCE(SUM(o.amt),0) FROM cal LEFT JOIN (SELECT d, SUM(amt) amt FROM o WHERE ok=1 GROUP BY d) t ON t.d=cal.d GROUP BY cal.d ORDER BY cal.d;
SELECT cal.d, COUNT(f.u) FROM cal LEFT JOIN (SELECT u, MIN(d) fd FROM o WHERE ok=1 GROUP BY u) f ON f.fd=cal.d GROUP BY cal.d ORDER BY cal.d;
