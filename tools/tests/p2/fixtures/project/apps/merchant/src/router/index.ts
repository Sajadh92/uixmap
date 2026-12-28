export const routes = [
  { path: '/orders', name: 'orders-list', meta: { staffOnly: true } },
  { path: '/orders/:id', name: 'order-details' },
];
