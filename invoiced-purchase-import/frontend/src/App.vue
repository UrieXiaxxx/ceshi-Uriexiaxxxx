<template>
  <div class="app-container">
    <el-container>
      <el-header>
        <div class="header-content">
          <h1>开票采购明细导入系统</h1>
          <el-menu mode="horizontal" :default-active="activeMenu" router>
            <el-menu-item index="/">数据导入</el-menu-item>
            <el-menu-item index="/preview">数据预览</el-menu-item>
          </el-menu>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.app-container {
  min-height: 100vh;
  background-color: #f5f7fa;
}

.el-header {
  background-color: #409eff;
  color: white;
  padding: 0 20px;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
}

.header-content h1 {
  font-size: 20px;
  font-weight: normal;
}

.el-main {
  padding: 20px;
}
</style>