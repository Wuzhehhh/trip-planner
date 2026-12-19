<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { checkHealth, generateTripPlan } from "./services/tripApi";
import type { HealthResponse, TripPlan, TripPlanRequest } from "./types/trip";

// ==================== 1. 后端健康状态（调用 GET /health） ====================
const backendStatus = ref<"checking" | "online" | "offline">("checking");
const healthInfo = ref<HealthResponse | null>(null);

async function refreshHealth() {
  backendStatus.value = "checking";
  try {
    healthInfo.value = await checkHealth();
    backendStatus.value = healthInfo.value.status === "ok" ? "online" : "offline";
  } catch {
    backendStatus.value = "offline";
  }
}

onMounted(() => {
  refreshHealth();
});

// ==================== 2. 行程表单数据（对应后端 TripPlanRequest） ====================
const form = reactive<TripPlanRequest>({
  city: "北京",
  start_date: "2026-12-20",
  end_date: "2026-12-21",
  preferences: "历史文化、地道美食",
  budget_level: "medium",
  transportation: "地铁+步行",
  accommodation: "经济型",
});

const quickCities = ["北京", "上海", "杭州", "成都", "西安"];
const budgetOptions: { value: TripPlanRequest["budget_level"]; label: string }[] = [
  { value: "low", label: "经济" },
  { value: "medium", label: "舒适" },
  { value: "high", label: "品质" },
];

// ==================== 3. 调用后端多 Agent 状态管理 ====================
const loading = ref(false);
const loadingStage = ref(0);
const loadingSteps = [
  "正在并发唤醒：景点专员 · 天气专员 · 酒店专员",
  "景点专员正在调用高德 API 获取真实坐标与地址",
  "总管 Agent 正在过滤噪音、结合实时天气编排每日行程",
  "Pydantic 数据安检门正在校验行程结构与预算闭环",
];
let stageTimer: number | null = null;

const errorMsg = ref("");
const plan = ref<TripPlan | null>(null);
const activeDayIndex = ref(0);

async function handleSubmit() {
  errorMsg.value = "";
  loading.value = true;
  loadingStage.value = 0;

  stageTimer = window.setInterval(() => {
    if (loadingStage.value < loadingSteps.length - 1) {
      loadingStage.value += 1;
    }
  }, 2200);

  try {
    const result = await generateTripPlan({ ...form });
    plan.value = result;
    activeDayIndex.value = 0;
    // 生成成功后平滑滚动到便当盒结果区
    window.setTimeout(() => {
      document.getElementById("overview")?.scrollIntoView({ behavior: "smooth" });
    }, 80);
  } catch (err) {
    errorMsg.value =
      err instanceof Error ? err.message : "请求失败，请确认后端服务已启动";
  } finally {
    loading.value = false;
    if (stageTimer !== null) {
      clearInterval(stageTimer);
      stageTimer = null;
    }
  }
}

// ==================== 4. 纯前端交互：切换天数、移除景点/餐食、实时重算预算 ====================
const currentDay = computed(() => {
  if (!plan.value || plan.value.days.length === 0) return null;
  return plan.value.days[activeDayIndex.value] ?? plan.value.days[0];
});

/** 响应式实时预算：当用户在页面删除景点或餐食时，总预算立刻联动重算（纯前端，0 延迟） */
const liveBudget = computed(() => {
  if (!plan.value) {
    return { attractions: 0, hotels: 0, meals: 0, transportation: 0, total: 0 };
  }
  let attractions = 0;
  let hotels = 0;
  let meals = 0;
  for (const day of plan.value.days) {
    for (const a of day.attractions) attractions += a.ticket_price || 0;
    for (const m of day.meals) meals += m.estimated_cost || 0;
    if (day.hotel) hotels += day.hotel.estimated_cost || 0;
  }
  const transportation = plan.value.budget?.total_transportation ?? 0;
  return {
    attractions,
    hotels,
    meals,
    transportation,
    total: attractions + hotels + meals + transportation,
  };
});

function removeAttraction(dayIdx: number, attrIdx: number) {
  plan.value?.days[dayIdx]?.attractions.splice(attrIdx, 1);
}

function removeMeal(dayIdx: number, mealIdx: number) {
  plan.value?.days[dayIdx]?.meals.splice(mealIdx, 1);
}

function mealTypeLabel(type: string): string {
  const map: Record<string, string> = {
    breakfast: "早餐",
    lunch: "午餐",
    dinner: "晚餐",
    snack: "小吃",
  };
  return map[type.toLowerCase()] ?? type;
}

function amapLink(lng: number, lat: number, name: string): string {
  return `https://uri.amap.com/marker?position=${lng},${lat}&name=${encodeURIComponent(name)}`;
}

function exportPdf() {
  window.print();
}
</script>

<template>
  <div class="page">
    <!-- 1. 极细毛玻璃顶栏（Sticky Glass Navbar） -->
    <header class="navbar">
      <div class="nav-inner">
        <a href="#planner" class="brand">
          <svg class="brand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="9" />
            <polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76" fill="currentColor" stroke="none" />
          </svg>
          <span>Trip Planner</span>
        </a>

        <nav class="nav-links">
          <a href="#planner">行程定制</a>
          <a v-if="plan" href="#overview">预算与天气</a>
          <a v-if="plan" href="#itinerary">每日安排</a>
        </nav>

        <button
          class="status-pill"
          :class="backendStatus"
          title="点击重新检测后端 /health 状态"
          @click="refreshHealth"
        >
          <span class="status-dot"></span>
          <span v-if="backendStatus === 'online'">后端已就绪</span>
          <span v-else-if="backendStatus === 'checking'">检测后端...</span>
          <span v-else>后端未连接</span>
        </button>
      </div>
    </header>

    <!-- 2. 满屏大片首屏（Hero + 极简定制表单） -->
    <section id="planner" class="hero-section">
      <div class="hero-header">
        <p class="eyebrow">MULTI-AGENT TRAVEL STUDIO</p>
        <h1 class="hero-title">
          下一段旅程，<span class="gradient-text">交给多智能体。</span>
        </h1>
        <p class="hero-subtitle">
          景点、天气、酒店三专员并发检索高德真实数据，总管 Agent 一键编排可落地的每日计划。
        </p>
      </div>

      <form class="planner-card" @submit.prevent="handleSubmit">
        <div class="quick-cities">
          <span class="quick-label">热门目的地</span>
          <button
            v-for="c in quickCities"
            :key="c"
            type="button"
            class="city-chip"
            :class="{ active: form.city === c }"
            @click="form.city = c"
          >
            {{ c }}
          </button>
        </div>

        <div class="form-grid">
          <label class="field">
            <span>目的地城市</span>
            <input v-model="form.city" type="text" placeholder="例如：北京" required />
          </label>

          <label class="field">
            <span>出发日期</span>
            <input v-model="form.start_date" type="date" required />
          </label>

          <label class="field">
            <span>返程日期</span>
            <input v-model="form.end_date" type="date" required />
          </label>

          <label class="field field-wide">
            <span>兴趣偏好</span>
            <input
              v-model="form.preferences"
              type="text"
              placeholder="例如：历史文化、地道美食、城市漫步"
            />
          </label>

          <div class="field">
            <span>预算水平</span>
            <div class="segmented">
              <button
                v-for="opt in budgetOptions"
                :key="opt.value"
                type="button"
                class="seg-btn"
                :class="{ active: form.budget_level === opt.value }"
                @click="form.budget_level = opt.value"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <label class="field">
            <span>交通方式</span>
            <select v-model="form.transportation">
              <option value="地铁+步行">地铁 + 步行</option>
              <option value="公共交通">公共交通</option>
              <option value="打车/网约车">打车 / 网约车</option>
              <option value="自驾">自驾</option>
            </select>
          </label>

          <label class="field">
            <span>住宿偏好</span>
            <select v-model="form.accommodation">
              <option value="经济型">经济型</option>
              <option value="舒适型">舒适型</option>
              <option value="高端品质">高端品质</option>
            </select>
          </label>
        </div>

        <div class="form-actions">
          <button type="submit" class="btn-primary" :disabled="loading">
            <span v-if="!loading">生成智能行程</span>
            <span v-else>多 Agent 协作中...</span>
          </button>
        </div>

        <!-- 多 Agent 协同加载进度条 -->
        <div v-if="loading" class="loading-panel">
          <div class="spinner"></div>
          <div>
            <p class="loading-title">{{ loadingSteps[loadingStage] }}</p>
            <p class="loading-sub">预计耗时 6–12 秒 · 正在请求 FastAPI（127.0.0.1:8000）</p>
          </div>
        </div>

        <!-- 后端 400 / 500 错误友好提示 -->
        <div v-if="errorMsg" class="error-banner">
          <strong>无法生成行程：</strong>{{ errorMsg }}
        </div>
      </form>
    </section>

    <!-- 3. 便当盒总览区（Bento Grid：纯黑预算 Pro 卡 + 实时天气 + 整体建议） -->
    <section v-if="plan" id="overview" class="results-section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="eyebrow">{{ plan.start_date }} — {{ plan.end_date }}</p>
            <h2 class="section-title">{{ plan.city }} · {{ plan.days.length }} 日行程蓝图</h2>
          </div>
          <button type="button" class="btn-secondary no-print" @click="exportPdf">
            打印 / 导出 PDF
          </button>
        </div>

        <div class="bento-grid">
          <!-- 大卡：纯黑 Pro 预算卡（实时联动重算） -->
          <div class="bento-card bento-budget">
            <p class="card-kicker-dark">ESTIMATED BUDGET · 实时联动</p>
            <div class="budget-total">¥{{ liveBudget.total.toLocaleString() }}</div>
            <p class="budget-hint">移除下方任意景点或餐食，预算将即时重算</p>
            <div class="budget-breakdown">
              <div class="budget-item">
                <span>门票</span>
                <strong>¥{{ liveBudget.attractions }}</strong>
              </div>
              <div class="budget-item">
                <span>酒店</span>
                <strong>¥{{ liveBudget.hotels }}</strong>
              </div>
              <div class="budget-item">
                <span>餐饮</span>
                <strong>¥{{ liveBudget.meals }}</strong>
              </div>
              <div class="budget-item">
                <span>交通</span>
                <strong>¥{{ liveBudget.transportation }}</strong>
              </div>
            </div>
          </div>

          <!-- 小卡：高德实时天气 -->
          <div class="bento-card bento-weather">
            <p class="card-kicker">AMAP LIVE WEATHER</p>
            <template v-if="plan.weather_info.length > 0">
              <div class="weather-temp">{{ plan.weather_info[0].temperature }}°C</div>
              <div class="weather-main">{{ plan.weather_info[0].weather }}</div>
              <div class="weather-meta">
                <span>风力 {{ plan.weather_info[0].wind || "—" }}</span>
                <span>湿度 {{ plan.weather_info[0].humidity || "—" }}%</span>
              </div>
              <p class="weather-date">监测时间：{{ plan.weather_info[0].date }}</p>
            </template>
            <p v-else class="muted">暂无实时天气数据</p>
          </div>

          <!-- 通栏卡：总管整体建议 -->
          <div class="bento-card bento-suggestions">
            <p class="card-kicker">ORCHESTRATOR INSIGHT · 总管建议</p>
            <p class="suggestions-text">{{ plan.overall_suggestions }}</p>
          </div>
        </div>

        <!-- 4. 每日行程区（纯前端切换天数 + 景点/餐饮/酒店卡片） -->
        <div id="itinerary" class="itinerary-block">
          <div class="day-tabs no-print">
            <button
              v-for="(day, idx) in plan.days"
              :key="day.date"
              type="button"
              class="day-tab"
              :class="{ active: idx === activeDayIndex }"
              @click="activeDayIndex = idx"
            >
              第 {{ idx + 1 }} 天 · {{ day.date }}
            </button>
          </div>

          <div v-if="currentDay" class="day-content">
            <!-- 景点列表 -->
            <div class="group-header">
              <h3>精选景点（{{ currentDay.attractions.length }}）</h3>
              <span class="group-tip">坐标来自高德地图真实 POI</span>
            </div>

            <div class="cards-grid">
              <article
                v-for="(attr, aIdx) in currentDay.attractions"
                :key="attr.name + aIdx"
                class="item-card"
              >
                <div class="item-top">
                  <span class="tag tag-blue">{{ attr.category || "景点" }}</span>
                  <button
                    type="button"
                    class="remove-btn no-print"
                    title="移除该景点并重算预算"
                    @click="removeAttraction(activeDayIndex, aIdx)"
                  >
                    移除
                  </button>
                </div>
                <h4 class="item-title">{{ attr.name }}</h4>
                <p class="item-desc">{{ attr.description || "推荐深度游览体验。" }}</p>
                <div class="item-meta">
                  <span>游玩约 {{ attr.visit_duration }} 分钟</span>
                  <span>门票 ¥{{ attr.ticket_price }}</span>
                  <span v-if="attr.rating">评分 {{ attr.rating }}</span>
                </div>
                <div class="item-footer">
                  <span class="address">{{ attr.address || "详见高德地图" }}</span>
                  <a
                    :href="amapLink(attr.location.longitude, attr.location.latitude, attr.name)"
                    target="_blank"
                    rel="noopener"
                    class="map-link"
                  >
                    高德定位 ›
                  </a>
                </div>
              </article>
            </div>

            <!-- 餐饮 + 酒店 双栏 -->
            <div class="two-col">
              <div class="sub-card">
                <div class="group-header">
                  <h3>地道餐饮（{{ currentDay.meals.length }}）</h3>
                </div>
                <ul class="meal-list">
                  <li v-for="(meal, mIdx) in currentDay.meals" :key="meal.name + mIdx" class="meal-row">
                    <div>
                      <span class="tag tag-gray">{{ mealTypeLabel(meal.type) }}</span>
                      <strong class="meal-name">{{ meal.name }}</strong>
                      <p v-if="meal.description" class="meal-desc">{{ meal.description }}</p>
                    </div>
                    <div class="meal-right">
                      <span class="price">¥{{ meal.estimated_cost }}</span>
                      <button
                        type="button"
                        class="remove-btn no-print"
                        @click="removeMeal(activeDayIndex, mIdx)"
                      >
                        移除
                      </button>
                    </div>
                  </li>
                </ul>
              </div>

              <div class="sub-card">
                <div class="group-header">
                  <h3>住宿与出行贴士</h3>
                </div>
                <div v-if="currentDay.hotel" class="hotel-box">
                  <div class="hotel-head">
                    <h4>{{ currentDay.hotel.name }}</h4>
                    <span class="price">¥{{ currentDay.hotel.estimated_cost }}/晚</span>
                  </div>
                  <p class="muted">{{ currentDay.hotel.address }} · {{ currentDay.hotel.distance }}</p>
                  <div class="hotel-tags">
                    <span class="tag tag-gray">{{ currentDay.hotel.type || "推荐住宿" }}</span>
                    <span v-if="currentDay.hotel.rating" class="tag tag-gray">评分 {{ currentDay.hotel.rating }}</span>
                  </div>
                </div>

                <div class="tip-box">
                  <p><strong>交通安排：</strong>{{ currentDay.transportation || "按需选择地铁或步行" }}</p>
                  <p v-if="currentDay.note"><strong>当日提醒：</strong>{{ currentDay.note }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <footer class="footer">
      <p>Trip Planner · 基于 Hello-Agents 多智能体架构 + FastAPI + Vue3 构建</p>
    </footer>
  </div>
</template>

<style scoped>
.page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 1. 极细毛玻璃顶栏 */
.navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  height: 52px;
  background: var(--apple-bg-glass-light);
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  border-bottom: 1px solid var(--apple-border-light);
}

.nav-inner {
  max-width: 1120px;
  height: 100%;
  margin: 0 auto;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
  color: var(--apple-text-primary);
  text-decoration: none;
  letter-spacing: -0.01em;
}

.brand-icon {
  width: 20px;
  height: 20px;
  color: var(--apple-blue);
}

.nav-links {
  display: flex;
  gap: 28px;
}

.nav-links a {
  font-size: 13px;
  color: var(--apple-text-secondary);
  text-decoration: none;
  transition: color 0.2s var(--apple-ease);
}

.nav-links a:hover {
  color: var(--apple-text-primary);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: var(--apple-radius-pill);
  border: 1px solid var(--apple-border-light);
  background: var(--apple-bg-white);
  font-size: 12px;
  color: var(--apple-text-secondary);
  cursor: pointer;
  transition: transform 0.2s var(--apple-ease);
}

.status-pill:hover {
  transform: scale(1.02);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #86868b;
}

.status-pill.online .status-dot {
  background: #30d158;
}

.status-pill.offline .status-dot {
  background: #ff3b30;
}

/* 2. Hero 首屏 */
.hero-section {
  max-width: 1040px;
  width: 100%;
  margin: 0 auto;
  padding: 72px 24px 88px;
}

.hero-header {
  text-align: center;
  margin-bottom: 44px;
}

.eyebrow {
  margin: 0 0 12px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--apple-text-secondary);
}

.hero-title {
  margin: 0 0 18px;
  font-size: clamp(36px, 5.5vw, 64px);
  font-weight: 700;
  line-height: 1.08;
  letter-spacing: -0.025em;
}

.gradient-text {
  background: var(--apple-grad-ai);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.hero-subtitle {
  max-width: 620px;
  margin: 0 auto;
  font-size: clamp(16px, 2vw, 20px);
  color: var(--apple-text-secondary);
}

.planner-card {
  background: var(--apple-bg-white);
  border-radius: var(--apple-radius-card);
  padding: 32px;
  border: 1px solid var(--apple-border-light);
  box-shadow: var(--apple-shadow-soft);
}

.quick-cities {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 24px;
}

.quick-label {
  font-size: 12px;
  color: var(--apple-text-tertiary);
  margin-right: 4px;
}

.city-chip {
  padding: 6px 14px;
  border-radius: var(--apple-radius-pill);
  border: 1px solid var(--apple-border-light);
  background: var(--apple-bg-gray);
  color: var(--apple-text-primary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s var(--apple-ease);
}

.city-chip.active,
.city-chip:hover {
  background: var(--apple-text-primary);
  color: #ffffff;
  border-color: var(--apple-text-primary);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-wide {
  grid-column: span 2;
}

.field > span {
  font-size: 13px;
  font-weight: 500;
  color: var(--apple-text-secondary);
}

.field input,
.field select {
  height: 44px;
  padding: 0 14px;
  border-radius: var(--apple-radius-input);
  border: 1px solid var(--apple-border-light);
  background: var(--apple-bg-gray);
  color: var(--apple-text-primary);
  font-size: 15px;
  outline: none;
  transition: all 0.2s var(--apple-ease);
}

.field input:focus,
.field select:focus {
  background: var(--apple-bg-white);
  border-color: var(--apple-blue);
  box-shadow: 0 0 0 4px rgba(0, 113, 227, 0.14);
}

.segmented {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background: var(--apple-bg-gray);
  padding: 4px;
  border-radius: var(--apple-radius-input);
  height: 44px;
}

.seg-btn {
  border: none;
  background: transparent;
  border-radius: 10px;
  font-size: 14px;
  color: var(--apple-text-secondary);
  cursor: pointer;
  transition: all 0.2s var(--apple-ease);
}

.seg-btn.active {
  background: var(--apple-bg-white);
  color: var(--apple-text-primary);
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.form-actions {
  margin-top: 26px;
  display: flex;
  justify-content: center;
}

.btn-primary {
  padding: 13px 36px;
  border-radius: var(--apple-radius-pill);
  border: none;
  background: var(--apple-blue);
  color: #ffffff;
  font-size: 16px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.25s var(--apple-ease);
}

.btn-primary:hover:not(:disabled) {
  background: var(--apple-blue-hover);
  transform: scale(1.02);
}

.btn-primary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 9px 18px;
  border-radius: var(--apple-radius-pill);
  border: 1px solid var(--apple-border-light);
  background: var(--apple-bg-white);
  color: var(--apple-text-primary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s var(--apple-ease);
}

.btn-secondary:hover {
  background: var(--apple-text-primary);
  color: #ffffff;
}

.loading-panel {
  margin-top: 22px;
  padding: 16px 20px;
  border-radius: 16px;
  background: var(--apple-bg-gray);
  display: flex;
  align-items: center;
  gap: 14px;
}

.spinner {
  width: 22px;
  height: 22px;
  border: 2.5px solid rgba(0, 113, 227, 0.2);
  border-top-color: var(--apple-blue);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  flex-shrink: 0;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.loading-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.loading-sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--apple-text-secondary);
}

.error-banner {
  margin-top: 18px;
  padding: 14px 18px;
  border-radius: 14px;
  background: #fff2f0;
  color: #c9342b;
  font-size: 14px;
}

/* 3. 便当盒总览区 */
.results-section {
  background: var(--apple-bg-gray);
  padding: 72px 24px 96px;
  flex: 1;
}

.container {
  max-width: 1120px;
  margin: 0 auto;
}

.section-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 32px;
  gap: 16px;
}

.section-title {
  margin: 0;
  font-size: clamp(28px, 3.6vw, 42px);
  font-weight: 700;
  letter-spacing: -0.02em;
}

.bento-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
  margin-bottom: 48px;
}

.bento-card {
  background: var(--apple-bg-white);
  border-radius: var(--apple-radius-card);
  padding: 32px;
  box-shadow: var(--apple-shadow-soft);
}

.bento-budget {
  background: var(--apple-bg-black);
  color: var(--apple-text-dark-primary);
}

.card-kicker {
  margin: 0 0 12px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--apple-text-tertiary);
}

.card-kicker-dark {
  margin: 0 0 10px;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--apple-text-dark-secondary);
}

.budget-total {
  font-size: clamp(40px, 5vw, 56px);
  font-weight: 700;
  letter-spacing: -0.03em;
  background: var(--apple-grad-pro);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  line-height: 1.1;
}

.budget-hint {
  margin: 8px 0 24px;
  font-size: 13px;
  color: var(--apple-text-dark-secondary);
}

.budget-breakdown {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  padding-top: 18px;
  border-top: 1px solid var(--apple-border-dark);
}

.budget-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.budget-item span {
  font-size: 12px;
  color: var(--apple-text-dark-secondary);
}

.budget-item strong {
  font-size: 18px;
  font-weight: 600;
}

.weather-temp {
  font-size: 48px;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.1;
}

.weather-main {
  font-size: 18px;
  font-weight: 600;
  margin-top: 6px;
}

.weather-meta {
  display: flex;
  gap: 16px;
  margin-top: 16px;
  font-size: 13px;
  color: var(--apple-text-secondary);
}

.weather-date {
  margin: 12px 0 0;
  font-size: 12px;
  color: var(--apple-text-tertiary);
}

.bento-suggestions {
  grid-column: span 2;
}

.suggestions-text {
  margin: 0;
  font-size: 16px;
  line-height: 1.65;
  color: var(--apple-text-primary);
}

/* 4. 每日行程 */
.day-tabs {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 28px;
}

.day-tab {
  padding: 10px 20px;
  border-radius: var(--apple-radius-pill);
  border: 1px solid var(--apple-border-light);
  background: var(--apple-bg-white);
  color: var(--apple-text-secondary);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s var(--apple-ease);
}

.day-tab.active {
  background: var(--apple-text-primary);
  color: #ffffff;
  border-color: var(--apple-text-primary);
}

.group-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 16px;
}

.group-header h3 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.group-tip {
  font-size: 12px;
  color: var(--apple-text-tertiary);
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 18px;
  margin-bottom: 28px;
}

.item-card,
.sub-card {
  background: var(--apple-bg-white);
  border-radius: var(--apple-radius-card);
  padding: 24px;
  box-shadow: var(--apple-shadow-soft);
  transition: transform 0.3s var(--apple-ease), box-shadow 0.3s var(--apple-ease);
}

.item-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--apple-shadow-hover);
}

.item-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.tag {
  display: inline-block;
  padding: 4px 10px;
  border-radius: var(--apple-radius-pill);
  font-size: 12px;
  font-weight: 500;
}

.tag-blue {
  background: rgba(0, 113, 227, 0.1);
  color: var(--apple-blue);
}

.tag-gray {
  background: var(--apple-bg-gray);
  color: var(--apple-text-secondary);
}

.remove-btn {
  border: none;
  background: transparent;
  color: var(--apple-text-tertiary);
  font-size: 12px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 8px;
}

.remove-btn:hover {
  background: #fff2f0;
  color: #c9342b;
}

.item-title {
  margin: 0 0 8px;
  font-size: 19px;
  font-weight: 600;
}

.item-desc {
  margin: 0 0 14px;
  font-size: 14px;
  color: var(--apple-text-secondary);
  line-height: 1.55;
}

.item-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 13px;
  color: var(--apple-text-primary);
  font-weight: 500;
  margin-bottom: 14px;
}

.item-footer {
  padding-top: 12px;
  border-top: 1px solid var(--apple-border-light);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  font-size: 12px;
}

.address {
  color: var(--apple-text-tertiary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.map-link {
  color: var(--apple-blue);
  text-decoration: none;
  font-weight: 500;
  flex-shrink: 0;
}

.map-link:hover {
  text-decoration: underline;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.meal-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.meal-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--apple-border-light);
}

.meal-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.meal-name {
  margin-left: 8px;
  font-size: 15px;
}

.meal-desc {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--apple-text-secondary);
}

.meal-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.price {
  font-weight: 600;
  font-size: 15px;
}

.hotel-box {
  padding-bottom: 16px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--apple-border-light);
}

.hotel-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
}

.hotel-head h4 {
  margin: 0 0 6px;
  font-size: 17px;
}

.hotel-tags {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

.tip-box p {
  margin: 0 0 10px;
  font-size: 14px;
  color: var(--apple-text-secondary);
  line-height: 1.6;
}

.tip-box p:last-child {
  margin-bottom: 0;
}

.muted {
  margin: 0;
  font-size: 13px;
  color: var(--apple-text-secondary);
}

.footer {
  background: var(--apple-bg-gray);
  border-top: 1px solid var(--apple-border-light);
  padding: 24px;
  text-align: center;
  font-size: 12px;
  color: var(--apple-text-tertiary);
}

@media (max-width: 820px) {
  .form-grid,
  .bento-grid,
  .two-col {
    grid-template-columns: 1fr;
  }
  .field-wide,
  .bento-suggestions {
    grid-column: span 1;
  }
  .budget-breakdown {
    grid-template-columns: repeat(2, 1fr);
  }
  .nav-links {
    display: none;
  }
}
</style>
