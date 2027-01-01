# النواقص في النظام الخلفي

| # | النقص | المطلوب | الأولوية | اللوحة والعنصر | الـ issue |
|---|---|---|---|---|---|
| 1 | مهام المريض ومنو خلصها وشوكت | `GET /api/patients/{id}/tasks` · id: string, text: string, due: string, done: string | عالية | staff/10-emergency: panel | - |
| 2 | إرسال أكثر من مطالبة بطلب واحد، ورجوع الأرقام اللي ما انرسلت | `POST /api/claims/send` · ids: array, failed: array | عالية | staff/30-claims: bulk bar | - |
| 3 | وقت انتظار كل مستوى، محسوب من آخر ساعتين | `GET /api/hall/levels` · wait: integer | متوسطة | hall/10-queue: waiting | - |
| 4 | أرقام الشهر للإدارة بورقة وحدة | `GET /api/reports/month` · month: string, totals: object | منخفضة | staff/claims | - |
