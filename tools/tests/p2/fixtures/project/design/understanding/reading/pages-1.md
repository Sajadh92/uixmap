# uixmap-reading v1
part: pages
reader: 1 of 1
interface: merchant
root: apps/merchant
## READ
- apps/merchant/src/router/index.ts | 1-4 of 4
- apps/merchant/src/pages/orders/index.vue | 1-6 of 6
- apps/merchant/src/pages/orders/details.vue | 1-3 of 3
- api/auth/roles.cs | 1-5 of 5
## SKIPPED
- apps/merchant/.env | secret
## FACTS
- screen | orders-list | Orders table | with refund, 50 rows on a page | apps/merchant/src/pages/orders/index.vue:2-5
- screen | order-details | Order details | apps/merchant/src/router/index.ts:3; apps/merchant/src/pages/orders/details.vue:1
- role | staff | Staff role next to the owner | api/auth/roles.cs:3-4
## UNKNOWN
- net | no offline code found | looked: apps/merchant/src/router/index.ts:1
