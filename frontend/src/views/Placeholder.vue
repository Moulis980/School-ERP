<template>
  <main class="mx-auto max-w-lg p-8">
    <h1 class="text-2xl font-semibold">{{ $route.name === 'unauthorized' ? 'Access denied' : 'Page not found' }}</h1>
    <a href="/desk" class="mt-5 inline-block text-primary-600">Open Desk</a>
  </main>
</template>
