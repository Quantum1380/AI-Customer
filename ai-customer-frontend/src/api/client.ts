import axios from 'axios';

export interface ChatRequest {
  message: string;
  session_id?: string;
}

export interface ChatResponse {
  answer: string;
  session_id: string;
  route: string;
  retrieval_sources: string[];
  latency_ms: number;
}

// --- 用户认证相关类型 ---
import type { TokenResponse, RegisterRequest, LoginRequest, UserProfile, UserUpdate, OrderDetail,
  ProductDetail, ProductListResponse,
  AddressInfo, AddressCreate, AddressUpdate,
  CreateOrderRequest, CreateOrderResponse, RefundRequest, RefundResponse } from '../types/user';

// 开发时走 vite proxy, 生产时走环境变量
const API_BASE_URL = import.meta.env.PROD
  ? (import.meta.env.VITE_API_URL || 'http://localhost:8000')
  : ''; // dev 时用相对路径走 proxy5173

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000, // 120s for LLM calls
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器：自动添加 JWT Token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Chat API ──────────────────────────────────────────────────────
export const chatAPI = {
  sendMessage: async (request: ChatRequest): Promise<ChatResponse> => {
    const response = await apiClient.post<ChatResponse>('/v1/chat', request);
    return response.data;
  },

  checkHealth: async (): Promise<{ status: string; db: string }> => {
    const response = await apiClient.get('/health');
    return response.data;
  },
};

// ── Auth API ──────────────────────────────────────────────────────
export const authAPI = {
  register: async (req: RegisterRequest): Promise<TokenResponse> => {
    const res = await apiClient.post<TokenResponse>('/v1/auth/register', req);
    return res.data;
  },

  login: async (req: LoginRequest): Promise<TokenResponse> => {
    const res = await apiClient.post<TokenResponse>('/v1/auth/login', req);
    return res.data;
  },
};

// ── User API ──────────────────────────────────────────────────────
export const userAPI = {
  getProfile: async (): Promise<UserProfile> => {
    const res = await apiClient.get<UserProfile>('/v1/user/profile');
    return res.data;
  },

  updateProfile: async (req: UserUpdate): Promise<UserProfile> => {
    const res = await apiClient.put<UserProfile>('/v1/user/profile', req);
    return res.data;
  },

  getOrders: async (): Promise<OrderDetail[]> => {
    const res = await apiClient.get<OrderDetail[]>('/v1/user/orders');
    return res.data;
  },
};

// ── Product API ────────────────────────────────────────────────────
export const productAPI = {
  list: async (params?: { category?: string; search?: string; page?: number; page_size?: number }): Promise<ProductListResponse> => {
    const res = await apiClient.get<ProductListResponse>('/v1/products', { params });
    return res.data;
  },

  getDetail: async (id: string): Promise<ProductDetail> => {
    const res = await apiClient.get<ProductDetail>(`/v1/products/${id}`);
    return res.data;
  },
};

// ── Address API ─────────────────────────────────────────────────────
export const addressAPI = {
  list: async (): Promise<AddressInfo[]> => {
    const res = await apiClient.get<AddressInfo[]>('/v1/user/addresses');
    return res.data;
  },

  create: async (req: AddressCreate): Promise<AddressInfo> => {
    const res = await apiClient.post<AddressInfo>('/v1/user/addresses', req);
    return res.data;
  },

  update: async (id: number, req: AddressUpdate): Promise<AddressInfo> => {
    const res = await apiClient.put<AddressInfo>(`/v1/user/addresses/${id}`, req);
    return res.data;
  },

  delete: async (id: number): Promise<void> => {
    await apiClient.delete(`/v1/user/addresses/${id}`);
  },
};

// ── Order API ───────────────────────────────────────────────────────
export const orderAPI = {
  create: async (req: CreateOrderRequest): Promise<CreateOrderResponse> => {
    const res = await apiClient.post<CreateOrderResponse>('/v1/orders', req);
    return res.data;
  },

  confirmReceipt: async (orderId: string): Promise<{ message: string }> => {
    const res = await apiClient.post(`/v1/orders/${orderId}/confirm-receipt`);
    return res.data;
  },

  requestRefund: async (orderId: string, req: RefundRequest): Promise<RefundResponse> => {
    const res = await apiClient.post<RefundResponse>(`/v1/orders/${orderId}/refund`, req);
    return res.data;
  },
};

export default apiClient;
