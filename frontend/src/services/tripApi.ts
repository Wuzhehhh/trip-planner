/**
 * 后端 API 请求封装（前端版“对外联络员”）。
 *
 * 把所有发给 FastAPI（8000 端口）的 fetch 请求收口在这里：
 * 1. checkHealth()      -> GET  /health
 * 2. generateTripPlan() -> POST /api/trip/plan
 */

import type { HealthResponse, TripPlan, TripPlanRequest } from "../types/trip";

const API_BASE_URL = "http://127.0.0.1:8000";

/** 调用健康检查接口，确认后端是否在线且 Key 已就绪。 */
export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/health`);
  if (!res.ok) {
    throw new Error(`健康检查失败（HTTP ${res.status}）`);
  }
  return (await res.json()) as HealthResponse;
}

/** 提交行程需求，调用后端多 Agent 生成完整 TripPlan。 */
export async function generateTripPlan(
  payload: TripPlanRequest
): Promise<TripPlan> {
  const res = await fetch(`${API_BASE_URL}/api/trip/plan`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    // 解析后端 FastAPI 返回的 {"detail": "..."} 中文报错信息
    let detail = `请求失败（HTTP ${res.status}）`;
    try {
      const errData = await res.json();
      if (errData?.detail) {
        detail =
          typeof errData.detail === "string"
            ? errData.detail
            : JSON.stringify(errData.detail);
      }
    } catch {
      // 忽略 JSON 解析失败，保留默认提示
    }
    throw new Error(detail);
  }

  return (await res.json()) as TripPlan;
}
