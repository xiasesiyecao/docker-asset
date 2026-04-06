<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import { setAuthSession } from '../auth'
import { login } from '../api/auth'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const form = reactive({
  username: 'admin',
  password: 'admin123456'
})

async function submit() {
  loading.value = true
  try {
    const session = await login(form)
    setAuthSession(session)
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/assets'
    await router.replace(redirect)
  } catch (error) {
    ElMessage.error('登录失败，请检查用户名和密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-shell">
    <div class="login-panel">
      <div class="login-copy">
        <div class="login-copy-top">
          <span class="login-badge">Docker Asset</span>
          <h1 class="login-title">镜像资产平台</h1>
          <p class="login-subtitle">
            提供统一的镜像资产登记、构建来源追踪与内容快照管理能力，满足企业内部镜像治理场景。
          </p>
        </div>

        <div class="login-feature-list">
          <div class="login-feature-item">
            <span class="login-feature-index">01</span>
            <div>
              <strong>镜像台账</strong>
              <p>统一登记镜像用途、维护人、运行时和复用建议。</p>
            </div>
          </div>
          <div class="login-feature-item">
            <span class="login-feature-index">02</span>
            <div>
              <strong>构建追踪</strong>
              <p>统一展示 GitLab 构建来源、构建文件路径及快照版本信息，提升变更追溯效率。</p>
            </div>
          </div>
        </div>

        <div class="login-hint-card">
          <div class="login-hint-title">默认演示账号</div>
          <div class="login-hint-row">
            <span>用户名</span>
            <code>admin</code>
          </div>
          <div class="login-hint-row">
            <span>密码</span>
            <code>admin123456</code>
          </div>
        </div>
      </div>

      <el-form class="login-form" :model="form" @submit.prevent="submit">
        <div class="login-form-head">
          <p class="login-form-eyebrow">Welcome Back</p>
          <h2 class="login-form-title">登录系统</h2>
          <p class="login-form-subtitle">输入账号后进入镜像资产台账管理台。</p>
        </div>

        <div class="login-field-block">
          <label class="login-field-label" for="login-username">用户名</label>
          <el-input id="login-username" v-model="form.username" placeholder="请输入用户名" size="large" />
        </div>

        <div class="login-field-block">
          <label class="login-field-label" for="login-password">密码</label>
          <el-input
            id="login-password"
            v-model="form.password"
            type="password"
            show-password
            placeholder="请输入密码"
            size="large"
            @keyup.enter="submit"
          />
        </div>

        <div class="login-form-footer">
          <el-button class="login-submit" type="primary" size="large" :loading="loading" @click="submit">
            进入资产台账
          </el-button>
          <p class="login-form-note">登录后即可查看列表、详情、新增和编辑镜像资产。</p>
        </div>
      </el-form>
    </div>
  </div>
</template>
