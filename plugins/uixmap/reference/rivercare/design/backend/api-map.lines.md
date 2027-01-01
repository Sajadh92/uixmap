# uixmap-api v1
- GET /api/emergency/patients | المرضى بالقسم هسه | in: level:integer, page:integer | out: id:string, name:string, level:integer, bed:string, wait:integer, vitals:object, next:string | roles: doctor, nurse, desk | list: page | server/openapi.yaml:6
- GET /api/patients/{id} | ملف مريض واحد | in: id:string | out: allergies:array, medicines:array, vitals:object, labs:array | roles: doctor, nurse | list: - | server/openapi.yaml:15
- GET /api/medicines | البحث بالأدوية الموجودة | in: q:string | out: name:string, way:string, stock:integer, price:integer | roles: doctor | list: search | server/openapi.yaml:23
- POST /api/orders/draft | حفظ مسودة الأمر | in: medicine:string, dose:number, every:integer, days:integer | out: id:string, saved:string | roles: doctor | list: - | server/openapi.yaml:31
- POST /api/orders/check | فحوص السلامة الستة | in: order:string | out: checks:array | roles: doctor | list: - | server/openapi.yaml:42
- POST /api/orders/{id}/sign | توقيع الطبيب أو الصيدلي | in: id:string, role:string | out: doctor:string, pharmacist:string | roles: doctor | list: - | server/openapi.yaml:50
- GET /api/claims | مطالبات التأمين مجمعة حسب الشركة | in: status:string, month:string, page:integer | out: id:string, patient:string, amount:integer, insurer:integer, status:string, sums:object | roles: desk | list: page | server/openapi.yaml:59
- GET /api/hall/calls | الأرقام اللي تنادت هسه | in: department:string | out: no:integer, room:string | roles: any | list: - | server/openapi.yaml:69
- GET /api/hall/levels | شكد ينتظرون بكل مستوى | in: department:string | out: level:integer, n:integer | roles: any | list: - | server/openapi.yaml:77
