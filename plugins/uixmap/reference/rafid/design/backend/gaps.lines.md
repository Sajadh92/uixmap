# uixmap-gaps v1
- patient-tasks | مهام المريض ومنو خلصها وشوكت | GET /api/patients/{id}/tasks | id:string, text:string, due:string, done:string | high | staff/emergency | الممرض يشوف المهمة الجاية بدون ما يرجع للورقة | server/openapi.yaml:15
- send-claims | إرسال أكثر من مطالبة بطلب واحد، ورجوع الأرقام اللي ما انرسلت | POST /api/claims/send | ids:array, failed:array | high | staff/claims | 1284 مطالبة بالشهر ما تنرسل وحدة وحدة | server/openapi.yaml:59
- waiting-times | وقت انتظار كل مستوى، محسوب من آخر ساعتين | GET /api/hall/levels | wait:integer | medium | hall/queue | الناس تبطل تسأل الاستقبال كل شوية | server/openapi.yaml:77
- month-report | أرقام الشهر للإدارة بورقة وحدة | GET /api/reports/month | month:string, totals:object | low | staff/claims | لوحة التقارير بعدها ما بدت | server/openapi.yaml:59
