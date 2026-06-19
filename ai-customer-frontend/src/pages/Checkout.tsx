import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { addressAPI, orderAPI } from '../api/client';
import type { AddressInfo, ProductBrief } from '../types/user';
import { ArrowLeft, MapPin, Plus, Check, ShoppingCart, Loader2, X } from 'lucide-react';

interface CheckoutItem {
  product_id: string;
  quantity: number;
  product: ProductBrief;
}

export function CheckoutPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const stateItems = (location.state as any)?.items as CheckoutItem[] | undefined;

  const [addresses, setAddresses] = useState<AddressInfo[]>([]);
  const [selectedAddr, setSelectedAddr] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [note, setNote] = useState('');
  const [result, setResult] = useState<{ order_id: string; total_amount: number; message: string } | null>(null);

  // Quick add address form
  const [showQuickAdd, setShowQuickAdd] = useState(false);
  const [addrForm, setAddrForm] = useState({
    name: '', phone: '', province: '', city: '', district: '', detail: '', is_default: false,
  });

  useEffect(() => {
    if (!stateItems || stateItems.length === 0) {
      navigate('/mall');
      return;
    }
    loadAddresses();
  }, []);

  const loadAddresses = async () => {
    try {
      const list = await addressAPI.list();
      setAddresses(list);
      const def = list.find((a) => a.is_default);
      if (def) setSelectedAddr(def.id);
      else if (list.length > 0) setSelectedAddr(list[0].id);
    } catch (err) {
      console.error('加载地址失败:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleQuickAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const newAddr = await addressAPI.create({
        ...addrForm,
        is_default: addresses.length === 0 ? true : addrForm.is_default,
      });
      setAddresses((prev) => [...prev, newAddr]);
      setSelectedAddr(newAddr.id);
      setShowQuickAdd(false);
      setAddrForm({ name: '', phone: '', province: '', city: '', district: '', detail: '', is_default: false });
    } catch (err) {
      console.error('添加地址失败:', err);
    }
  };

  const handleSubmit = async () => {
    if (!selectedAddr || !stateItems) return;
    setSubmitting(true);
    try {
      const res = await orderAPI.create({
        items: stateItems.map((si) => ({ product_id: si.product_id, quantity: si.quantity })),
        address_id: selectedAddr,
        note,
      });
      setResult(res);
    } catch (err: any) {
      alert(err.response?.data?.detail || '下单失败，请重试');
    } finally {
      setSubmitting(false);
    }
  };

  const totalAmount = stateItems
    ? stateItems.reduce((sum, si) => sum + si.product.price * si.quantity, 0)
    : 0;

  // Success screen
  if (result) {
    return (
      <div className="h-full overflow-y-auto bg-gradient-to-br from-gray-50 via-white to-violet-50">
        <div className="max-w-lg mx-auto p-6 pt-20">
          <div className="bg-white dark:bg-gray-800 rounded-3xl border border-gray-100 dark:border-gray-700 p-8 text-center shadow-sm">
            <div className="w-20 h-20 rounded-full bg-green-100 dark:bg-green-900/20 flex items-center justify-center mx-auto mb-6">
              <Check className="w-10 h-10 text-green-500" />
            </div>
            <h2 className="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-2">下单成功！</h2>
            <p className="text-gray-500 dark:text-gray-400 mb-6">{result.message}</p>

            <div className="bg-gray-50 dark:bg-gray-700/50 rounded-2xl p-5 mb-6 text-left space-y-3">
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">订单编号</span>
                <span className="text-gray-800 dark:text-gray-200 font-mono font-medium">{result.order_id}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">订单状态</span>
                <span className="text-blue-600 dark:text-blue-400 font-medium">已付款</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">付款金额</span>
                <span className="text-lg font-bold text-red-500">¥{result.total_amount.toFixed(2)}</span>
              </div>
            </div>

            <div className="flex gap-3">
              <button
                onClick={() => navigate('/user')}
                className="flex-1 px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-600 text-gray-600 dark:text-gray-400 text-sm font-medium hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
              >
                查看订单
              </button>
              <button
                onClick={() => navigate('/mall')}
                className="flex-1 px-4 py-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 text-white text-sm font-medium hover:from-violet-600 hover:to-purple-700 transition-all shadow-md"
              >
                继续购物
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!stateItems || stateItems.length === 0) return null;

  return (
    <div className="h-full overflow-y-auto bg-gradient-to-br from-gray-50 via-white to-violet-50">
      <div className="max-w-2xl mx-auto p-6">
        {/* Header */}
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate(-1)}
            className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h2 className="text-xl font-bold text-gray-800 dark:text-gray-100">确认订单</h2>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-6 h-6 animate-spin text-violet-500" />
          </div>
        ) : (
          <div className="space-y-5">
            {/* Order items */}
            <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5">
              <h3 className="text-sm font-semibold text-gray-800 dark:text-gray-100 mb-3 flex items-center gap-2">
                <ShoppingCart className="w-4 h-4 text-violet-500" />
                商品明细
              </h3>
              <div className="divide-y divide-gray-100 dark:divide-gray-700">
                {stateItems.map((si) => (
                  <div key={si.product_id} className="flex items-center justify-between py-3">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-800 dark:text-gray-100 truncate">{si.product.name}</p>
                      <p className="text-xs text-gray-400">¥{si.product.price.toFixed(2)} × {si.quantity}</p>
                    </div>
                    <span className="text-sm font-semibold text-gray-800 dark:text-gray-100">
                      ¥{(si.product.price * si.quantity).toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-between pt-3 mt-3 border-t border-gray-100 dark:border-gray-700">
                <span className="text-sm text-gray-600 dark:text-gray-400">合计</span>
                <span className="text-xl font-bold text-red-500">¥{totalAmount.toFixed(2)}</span>
              </div>
            </div>

            {/* Address selection */}
            <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5">
              <h3 className="text-sm font-semibold text-gray-800 dark:text-gray-100 mb-3 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-violet-500" />
                收货地址
              </h3>

              {addresses.length === 0 && !showQuickAdd ? (
                <div className="text-center py-4">
                  <p className="text-sm text-gray-400 mb-3">暂无收货地址</p>
                  <button
                    onClick={() => setShowQuickAdd(true)}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-violet-50 dark:bg-violet-900/20 text-violet-600 dark:text-violet-400 text-sm font-medium hover:bg-violet-100 dark:hover:bg-violet-900/30 transition-colors"
                  >
                    <Plus className="w-4 h-4" />
                    新增地址
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  {addresses.map((addr) => (
                    <div
                      key={addr.id}
                      onClick={() => setSelectedAddr(addr.id)}
                      className={`p-3 rounded-xl border-2 cursor-pointer transition-all ${
                        selectedAddr === addr.id
                          ? 'border-violet-500 bg-violet-50 dark:bg-violet-900/20'
                          : 'border-gray-100 dark:border-gray-700 hover:border-gray-200 dark:hover:border-gray-600'
                      }`}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="text-sm font-medium text-gray-800 dark:text-gray-100">{addr.name}</span>
                            <span className="text-xs text-gray-400">{addr.phone}</span>
                            {addr.is_default && (
                              <span className="text-xs px-1.5 py-0.5 rounded bg-violet-100 dark:bg-violet-900/30 text-violet-600 dark:text-violet-400">默认</span>
                            )}
                          </div>
                          <p className="text-xs text-gray-500 dark:text-gray-400">
                            {addr.province} {addr.city} {addr.district} {addr.detail}
                          </p>
                        </div>
                        {selectedAddr === addr.id && (
                          <Check className="w-5 h-5 text-violet-500 flex-shrink-0" />
                        )}
                      </div>
                    </div>
                  ))}

                  <button
                    onClick={() => setShowQuickAdd(!showQuickAdd)}
                    className="w-full flex items-center justify-center gap-1.5 py-2.5 text-sm text-violet-500 hover:text-violet-600 font-medium transition-colors"
                  >
                    {showQuickAdd ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
                    {showQuickAdd ? '取消新增' : '新增收货地址'}
                  </button>
                </div>
              )}

              {/* Quick add form */}
              {showQuickAdd && (
                <form onSubmit={handleQuickAdd} className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-700 space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <input
                      required
                      placeholder="收货人姓名"
                      value={addrForm.name}
                      onChange={(e) => setAddrForm((f) => ({ ...f, name: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none"
                    />
                    <input
                      required
                      placeholder="手机号"
                      value={addrForm.phone}
                      onChange={(e) => setAddrForm((f) => ({ ...f, phone: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none"
                    />
                  </div>
                  <div className="grid grid-cols-3 gap-3">
                    <input required placeholder="省" value={addrForm.province} onChange={(e) => setAddrForm((f) => ({ ...f, province: e.target.value }))} className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                    <input required placeholder="市" value={addrForm.city} onChange={(e) => setAddrForm((f) => ({ ...f, city: e.target.value }))} className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                    <input required placeholder="区/县" value={addrForm.district} onChange={(e) => setAddrForm((f) => ({ ...f, district: e.target.value }))} className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                  </div>
                  <input
                    required
                    placeholder="详细地址（街道、门牌号等）"
                    value={addrForm.detail}
                    onChange={(e) => setAddrForm((f) => ({ ...f, detail: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none"
                  />
                  <button type="submit" className="w-full py-2.5 rounded-xl bg-violet-500 text-white text-sm font-medium hover:bg-violet-600 transition-colors">
                    保存地址
                  </button>
                </form>
              )}
            </div>

            {/* Note */}
            <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5">
              <label className="text-sm font-semibold text-gray-800 dark:text-gray-100 block mb-2">订单备注（选填）</label>
              <textarea
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="如有特殊需求请在此备注..."
                rows={2}
                className="w-full px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none resize-none"
              />
            </div>

            {/* Submit */}
            <button
              onClick={handleSubmit}
              disabled={!selectedAddr || submitting}
              className="w-full flex items-center justify-center gap-2 py-4 rounded-2xl bg-gradient-to-r from-violet-500 to-purple-600 text-white text-base font-bold hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg hover:shadow-xl disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {submitting ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <Check className="w-5 h-5" />
              )}
              {submitting ? '提交中...' : `确认下单 ¥${totalAmount.toFixed(2)}`}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
