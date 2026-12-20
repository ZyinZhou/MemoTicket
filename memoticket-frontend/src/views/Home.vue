<template>
  <div class="home-page">
    <header class="topbar">
      <div class="brand">MemoTicket</div>

      <nav class="nav-links">
        <router-link to="/">??</router-link>
        <router-link to="/community">????</router-link>
        <router-link to="/community/feed">????</router-link>
        <router-link to="/teams">????</router-link>
        <router-link to="/recommendations">????</router-link>
        <router-link v-if="isLoggedIn" to="/tickets">????</router-link>
        <router-link v-if="isLoggedIn" to="/achievements">????</router-link>
        <router-link v-if="isLoggedIn" to="/profile">????</router-link>
      </nav>

      <div class="auth-links">
        <template v-if="isLoggedIn">
          <router-link to="/profile">???</router-link>
        </template>
        <template v-else>
          <router-link to="/login">??</router-link>
          <router-link to="/register">??</router-link>
        </template>
      </div>
    </header>

    <main class="home-content">
      <h1>????????????</h1>
      <p>???????????????????????????????????</p>

      <div class="entry-cards">
        <router-link class="entry-card" to="/community">
          <h2>????</h2>
          <p>??????????????</p>
        </router-link>

        <router-link class="entry-card" to="/community/feed">
          <h2>????</h2>
          <p>?????????????</p>
        </router-link>

        <router-link class="entry-card" to="/share/create">
          <h2>????</h2>
          <p>????????????</p>
        </router-link>

        <router-link class="entry-card" to="/teams">
          <h2>????</h2>
          <p>??????????????</p>
        </router-link>

        <router-link class="entry-card" to="/recommendations">
          <h2>????</h2>
          <p>??????????????</p>
        </router-link>

        <router-link v-if="isLoggedIn" class="entry-card" to="/tickets">
          <h2>????</h2>
          <p>??????????</p>
        </router-link>

        <router-link v-if="isLoggedIn" class="entry-card" to="/achievements">
          <h2>????</h2>
          <p>?????????????</p>
        </router-link>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const isLoggedIn = ref(Boolean(localStorage.getItem('token')))

watch(
  () => route.path,
  () => {
    isLoggedIn.value = Boolean(localStorage.getItem('token'))
  }
)
</script>

<style scoped>
.home-page {
  min-height: 100vh;
  background: #f5f7fa;
}

.topbar {
  display: flex;
  align-items: center;
  padding: 18px 40px;
  background: #ffffff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  gap: 16px;
  flex-wrap: wrap;
}

.brand {
  font-size: 22px;
  font-weight: 700;
  margin-right: 24px;
}

.nav-links,
.auth-links {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.nav-links {
  flex: 1;
}

a {
  color: #333;
  text-decoration: none;
}

.router-link-active {
  color: #409eff;
}

.home-content {
  max-width: 1100px;
  margin: 0 auto;
  padding: 80px 24px;
  text-align: center;
}

.home-content h1 {
  font-size: 36px;
  margin-bottom: 16px;
}

.home-content p {
  color: #666;
}

.entry-cards {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 24px;
  margin-top: 48px;
}

.entry-card {
  width: 240px;
  padding: 28px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
  text-align: left;
}

.entry-card h2 {
  margin-top: 0;
  margin-bottom: 10px;
}
</style>
