<template>
  <OrdersTable :rows="rows" @refund="refund" />
</template>
<script setup>
const pageSize = 50;
</script>
