/**
 * TypeScript 数据模型：前端的数据契约。
 *
 * 与后端 backend/app/models/schemas.py 中的 9 个 Pydantic 模型 100% 一一对应！
 * 好处：只要字段名拼错（比如把 budget.total 写成 budget.sum），
 * 编辑器会立刻标红报错，防止联调时出现空白数据。
 */

export interface Location {
  longitude: number;
  latitude: number;
}

export interface Attraction {
  name: string;
  address: string;
  location: Location;
  visit_duration: number;
  description: string;
  category: string;
  rating?: number | null;
  image_url?: string | null;
  ticket_price: number;
}

export interface Meal {
  type: string;
  name: string;
  address?: string | null;
  location?: Location | null;
  description?: string | null;
  estimated_cost: number;
}

export interface Hotel {
  name: string;
  address: string;
  location?: Location | null;
  price_range: string;
  rating: string;
  distance: string;
  type: string;
  estimated_cost: number;
}

export interface WeatherInfo {
  date: string;
  temperature: number;
  weather: string;
  wind: string;
  humidity: string;
}

export interface DayPlan {
  date: string;
  attractions: Attraction[];
  meals: Meal[];
  hotel?: Hotel | null;
  transportation: string;
  note: string;
}

export interface Budget {
  total_attractions: number;
  total_hotels: number;
  total_meals: number;
  total_transportation: number;
  total: number;
}

export interface TripPlan {
  city: string;
  start_date: string;
  end_date: string;
  days: DayPlan[];
  weather_info: WeatherInfo[];
  overall_suggestions: string;
  budget?: Budget | null;
}

export interface TripPlanRequest {
  city: string;
  start_date: string;
  end_date: string;
  preferences: string;
  budget_level: "low" | "medium" | "high";
  transportation: string;
  accommodation: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  keys_ready: {
    amap: boolean;
    unsplash: boolean;
    deepseek: boolean;
  };
}
