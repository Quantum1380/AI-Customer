/** 用户相关类型定义 */
export interface UserInfo {
  id: string;
  name: string;
  email: string;
  phone: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserInfo;
}

export interface RegisterRequest {
  name: string;
  email: string;
  phone?: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  phone: string;
  created_at: string;
}

export interface UserUpdate {
  name?: string;
  phone?: string;
  password?: string;
}

export interface LogisticsInfo {
  tracking_number: string;
  carrier: string;
  status: string;
  current_location: string;
  estimated_delivery: string;
}

export interface OrderItemInfo {
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: number;
}

export interface OrderDetail {
  id: string;
  status: string;
  total_amount: number;
  created_at: string;
  address: string;
  logistics: LogisticsInfo | null;
  refund_status: string | null;
  items: OrderItemInfo[];
}

export const getOrderStatusLabel = (status: string): string => {
  const labels: Record<string, string> = {
    pending: '待付款',
    paid: '已付款',
    processing: '处理中',
    shipped: '已发货',
    delivered: '已送达',
    cancelled: '已取消',
    refunded: '已退款',
  };
  return labels[status] || status;
};

export const getOrderStatusColor = (status: string): string => {
  const colors: Record<string, string> = {
    pending: 'bg-yellow-100 text-yellow-700',
    paid: 'bg-blue-100 text-blue-700',
    processing: 'bg-indigo-100 text-indigo-700',
    shipped: 'bg-purple-100 text-purple-700',
    delivered: 'bg-green-100 text-green-700',
    cancelled: 'bg-gray-100 text-gray-600',
    refunded: 'bg-red-100 text-red-700',
  };
  return colors[status] || 'bg-gray-100 text-gray-600';
};

// ── 商品 ──────────────────────────────────────────────────────────────
export interface ProductBrief {
  id: string;
  name: string;
  price: number;
  category: string;
  stock: number;
  description: string;
}

export interface ProductDetail {
  id: string;
  name: string;
  description: string;
  price: number;
  category: string;
  stock: number;
  created_at: string;
}

export interface ProductListResponse {
  items: ProductBrief[];
  total: number;
  page: number;
  page_size: number;
}

// ── 收货地址 ──────────────────────────────────────────────────────────
export interface AddressInfo {
  id: number;
  user_id: string;
  name: string;
  phone: string;
  province: string;
  city: string;
  district: string;
  detail: string;
  is_default: boolean;
  created_at: string;
}

export interface AddressCreate {
  name: string;
  phone: string;
  province: string;
  city: string;
  district: string;
  detail: string;
  is_default: boolean;
}

export interface AddressUpdate {
  name?: string;
  phone?: string;
  province?: string;
  city?: string;
  district?: string;
  detail?: string;
  is_default?: boolean;
}

// ── 订单操作 ──────────────────────────────────────────────────────────
export interface OrderItemRequest {
  product_id: string;
  quantity: number;
}

export interface CreateOrderRequest {
  items: OrderItemRequest[];
  address_id: number;
  note: string;
}

export interface CreateOrderResponse {
  order_id: string;
  status: string;
  total_amount: number;
  message: string;
}

export interface RefundRequest {
  reason: string;
}

export interface RefundResponse {
  refund_id: number;
  order_id: string;
  status: string;
  amount: number;
  reason: string;
  message: string;
}
