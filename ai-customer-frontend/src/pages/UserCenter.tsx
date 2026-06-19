import { useState, useEffect, type FormEvent } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { userAPI, addressAPI, orderAPI } from '../api/client';
import type { UserProfile, OrderDetail, AddressInfo, AddressCreate } from '../types/user';
import { getOrderStatusLabel, getOrderStatusColor } from '../types/user';
import { User, Package, MapPin, Edit3, Save, X, Plus, Check, Trash2, RotateCcw, Box } from 'lucide-react';

export function UserCenterPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'profile' | 'orders' | 'addresses'>('profile');
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [orders, setOrders] = useState<OrderDetail[]>([]);
  const [addresses, setAddresses] = useState<AddressInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState('');
  const [editPhone, setEditPhone] = useState('');
  const [editPassword, setEditPassword] = useState('');
  const [saveMsg, setSaveMsg] = useState('');

  // Address form
  const [showAddrForm, setShowAddrForm] = useState(false);
  const [editingAddrId, setEditingAddrId] = useState<number | null>(null);
  const [addrForm, setAddrForm] = useState<AddressCreate>({
    name: '', phone: '', province: '', city: '', district: '', detail: '', is_default: false,
  });

  // Refund dialog
  const [refundingOrderId, setRefundingOrderId] = useState<string | null>(null);
  const [refundReason, setRefundReason] = useState('');
  const [actionMsg, setActionMsg] = useState('');

  const loadAll = async () => {
    try {
      const [p, o, a] = await Promise.all([
        userAPI.getProfile(),
        userAPI.getOrders(),
        addressAPI.list(),
      ]);
      setProfile(p);
      setOrders(o);
      setAddresses(a);
      setEditName(p.name);
      setEditPhone(p.phone);
    } catch (err) {
      console.error('加载失败:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  // ── Profile ──────────────────────────────────────────────────────
  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setSaveMsg('');
    try {
      const updated = await userAPI.updateProfile({
        name: editName,
        phone: editPhone,
        password: editPassword || undefined,
      });
      setProfile(updated);
      setEditPassword('');
      setEditing(false);
      setSaveMsg('保存成功！');
    } catch (err: any) {
      setSaveMsg(err.response?.data?.detail || '保存失败');
    }
  };

  // ── Address ──────────────────────────────────────────────────────
  const openNewAddr = () => {
    setEditingAddrId(null);
    setAddrForm({ name: '', phone: '', province: '', city: '', district: '', detail: '', is_default: false });
    setShowAddrForm(true);
  };

  const openEditAddr = (addr: AddressInfo) => {
    setEditingAddrId(addr.id);
    setAddrForm({
      name: addr.name, phone: addr.phone, province: addr.province, city: addr.city,
      district: addr.district, detail: addr.detail, is_default: addr.is_default,
    });
    setShowAddrForm(true);
  };

  const handleSaveAddr = async (e: FormEvent) => {
    e.preventDefault();
    try {
      if (editingAddrId) {
        const updated = await addressAPI.update(editingAddrId, addrForm);
        setAddresses((prev) => prev.map((a) => (a.id === editingAddrId ? updated : a)));
      } else {
        const created = await addressAPI.create(addrForm);
        setAddresses((prev) => [...prev, created]);
      }
      setShowAddrForm(false);
    } catch (err: any) {
      alert(err.response?.data?.detail || '操作失败');
    }
  };

  const handleDeleteAddr = async (id: number) => {
    if (!confirm('确定删除该地址？')) return;
    try {
      await addressAPI.delete(id);
      setAddresses((prev) => prev.filter((a) => a.id !== id));
    } catch (err: any) {
      alert(err.response?.data?.detail || '删除失败');
    }
  };

  // ── Order Actions ────────────────────────────────────────────────
  const handleConfirmReceipt = async (orderId: string) => {
    try {
      await orderAPI.confirmReceipt(orderId);
      setOrders((prev) =>
        prev.map((o) => (o.id === orderId ? { ...o, status: 'delivered' } : o))
      );
      setActionMsg('确认收货成功！');
      setTimeout(() => setActionMsg(''), 3000);
    } catch (err: any) {
      alert(err.response?.data?.detail || '操作失败');
    }
  };

  const handleRefund = async () => {
    if (!refundingOrderId || !refundReason.trim()) return;
    try {
      const res = await orderAPI.requestRefund(refundingOrderId, { reason: refundReason });
      setOrders((prev) =>
        prev.map((o) => (o.id === refundingOrderId ? { ...o, status: 'refunded', refund_status: 'approved' } : o))
      );
      setRefundingOrderId(null);
      setRefundReason('');
      setActionMsg(res.message);
      setTimeout(() => setActionMsg(''), 3000);
    } catch (err: any) {
      alert(err.response?.data?.detail || '申请退款失败');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-6 h-6 rounded-full border-2 border-violet-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  const tabs = [
    { key: 'profile' as const, label: '个人资料', icon: User },
    { key: 'orders' as const, label: '我的订单', icon: Package },
    { key: 'addresses' as const, label: '收货地址', icon: MapPin },
  ];

  return (
    <div className="h-full overflow-y-auto">
      <div className="max-w-3xl mx-auto p-6">
        {/* Header */}
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-800 dark:text-gray-100">用户中心</h2>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {user?.name}，欢迎回来
          </p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-6 bg-gray-100 dark:bg-gray-800 rounded-xl p-1">
          {tabs.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              className={`flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === key
                  ? 'bg-white dark:bg-gray-700 text-violet-700 dark:text-violet-300 shadow-sm'
                  : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </div>

        {actionMsg && (
          <div className="mb-4 px-4 py-2.5 rounded-xl bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-400 border border-green-200 dark:border-green-800 text-sm">
            {actionMsg}
          </div>
        )}

        {/* Profile Tab */}
        {activeTab === 'profile' && profile && (
          <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-6">
            {saveMsg && (
              <div className={`px-4 py-2.5 rounded-xl mb-4 text-sm ${
                saveMsg === '保存成功！'
                  ? 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-400 border border-green-200 dark:border-green-800'
                  : 'bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-400 border border-red-200 dark:border-red-800'
              }`}>
                {saveMsg}
              </div>
            )}

            {!editing ? (
              <div className="space-y-4">
                <div className="flex items-center gap-4 pb-4 border-b border-gray-100 dark:border-gray-700">
                  <div className="w-16 h-16 rounded-full bg-gradient-to-br from-violet-400 to-purple-500 flex items-center justify-center text-white text-xl font-bold shadow-md">
                    {profile.name.charAt(0)}
                  </div>
                  <div>
                    <h3 className="text-lg font-semibold text-gray-800 dark:text-gray-100">{profile.name}</h3>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{profile.email}</p>
                  </div>
                </div>
                <InfoRow label="用户 ID" value={profile.id} />
                <InfoRow label="邮箱" value={profile.email} />
                <InfoRow label="手机号" value={profile.phone || '未设置'} />
                <InfoRow label="注册时间" value={new Date(profile.created_at).toLocaleString('zh-CN')} />
                <button
                  onClick={() => setEditing(true)}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg bg-violet-50 dark:bg-violet-900/20 text-violet-600 dark:text-violet-400 text-sm font-medium hover:bg-violet-100 dark:hover:bg-violet-900/30 transition-colors"
                >
                  <Edit3 className="w-4 h-4" />
                  编辑资料
                </button>
              </div>
            ) : (
              <form onSubmit={handleSaveProfile} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">用户名</label>
                  <input type="text" value={editName} onChange={(e) => setEditName(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">手机号</label>
                  <input type="tel" value={editPhone} onChange={(e) => setEditPhone(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">新密码（留空不修改）</label>
                  <input type="password" value={editPassword} onChange={(e) => setEditPassword(e.target.value)}
                    placeholder="至少6位" minLength={6}
                    className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                </div>
                <div className="flex gap-3 pt-2">
                  <button type="submit" className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 text-white text-sm font-medium hover:from-violet-600 hover:to-purple-700 transition-all shadow-md">
                    <Save className="w-4 h-4" />保存
                  </button>
                  <button type="button" onClick={() => { setEditing(false); setEditPassword(''); }}
                    className="flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 text-sm font-medium hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
                    <X className="w-4 h-4" />取消
                  </button>
                </div>
              </form>
            )}
          </div>
        )}

        {/* Orders Tab */}
        {activeTab === 'orders' && (
          <div className="space-y-4">
            {orders.length === 0 ? (
              <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-12 text-center">
                <Box className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500 dark:text-gray-400">暂无订单</p>
              </div>
            ) : (
              orders.map((order) => (
                <div key={order.id} className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-mono text-gray-600 dark:text-gray-300">{order.id}</span>
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${getOrderStatusColor(order.status)}`}>
                      {getOrderStatusLabel(order.status)}
                    </span>
                  </div>

                  {/* Order items */}
                  {order.items && order.items.length > 0 && (
                    <div className="border-t border-b border-gray-50 dark:border-gray-700 py-2 space-y-1">
                      {order.items.map((item, idx) => (
                        <div key={idx} className="flex justify-between text-sm">
                          <span className="text-gray-600 dark:text-gray-300 truncate flex-1">{item.product_name}</span>
                          <span className="text-gray-500 dark:text-gray-400 ml-2">×{item.quantity}</span>
                          <span className="text-gray-700 dark:text-gray-300 ml-2">¥{item.unit_price.toFixed(2)}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-500 dark:text-gray-400">金额</span>
                    <span className="text-lg font-semibold text-gray-800 dark:text-gray-100">¥{order.total_amount.toFixed(2)}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-500 dark:text-gray-400">下单时间</span>
                    <span className="text-gray-700 dark:text-gray-300">{new Date(order.created_at).toLocaleString('zh-CN')}</span>
                  </div>
                  {order.address && (
                    <div className="flex items-start justify-between text-sm">
                      <span className="text-gray-500 dark:text-gray-400 flex-shrink-0 mr-2">收货地址</span>
                      <span className="text-gray-700 dark:text-gray-300 text-right">{order.address}</span>
                    </div>
                  )}

                  {order.logistics && (
                    <div className="border-t border-gray-100 dark:border-gray-700 pt-3 mt-3">
                      <p className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">物流信息</p>
                      <div className="grid grid-cols-2 gap-2 text-sm">
                        <span className="text-gray-500">快递单号</span>
                        <span className="text-gray-700 dark:text-gray-300">{order.logistics.tracking_number}</span>
                        <span className="text-gray-500">承运商</span>
                        <span className="text-gray-700 dark:text-gray-300">{order.logistics.carrier}</span>
                        <span className="text-gray-500">状态</span>
                        <span className="text-gray-700 dark:text-gray-300">{order.logistics.status}</span>
                        <span className="text-gray-500">当前位置</span>
                        <span className="text-gray-700 dark:text-gray-300">{order.logistics.current_location}</span>
                      </div>
                    </div>
                  )}
                  {order.refund_status && (
                    <div className="border-t border-gray-100 dark:border-gray-700 pt-3">
                      <span className="text-xs text-orange-600 dark:text-orange-400">
                        退款状态: {order.refund_status === 'approved' ? '已通过' : order.refund_status === 'completed' ? '已完成' : order.refund_status}
                      </span>
                    </div>
                  )}

                  {/* Order actions */}
                  <div className="border-t border-gray-100 dark:border-gray-700 pt-3 flex gap-2 flex-wrap">
                    {order.status === 'shipped' && (
                      <button
                        onClick={() => handleConfirmReceipt(order.id)}
                        className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-green-50 dark:bg-green-900/20 text-green-600 dark:text-green-400 text-xs font-medium hover:bg-green-100 dark:hover:bg-green-900/30 transition-colors"
                      >
                        <Check className="w-3.5 h-3.5" />
                        确认收货
                      </button>
                    )}
                    {['paid', 'processing', 'shipped', 'delivered'].includes(order.status) && !order.refund_status && (
                      <button
                        onClick={() => { setRefundingOrderId(order.id); setRefundReason(''); }}
                        className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-orange-50 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400 text-xs font-medium hover:bg-orange-100 dark:hover:bg-orange-900/30 transition-colors"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                        申请退款
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* Addresses Tab */}
        {activeTab === 'addresses' && (
          <div className="space-y-4">
            {addresses.length === 0 && !showAddrForm ? (
              <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-12 text-center">
                <MapPin className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500 dark:text-gray-400 mb-4">暂无收货地址</p>
                <button onClick={openNewAddr}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-violet-50 dark:bg-violet-900/20 text-violet-600 dark:text-violet-400 text-sm font-medium hover:bg-violet-100 dark:hover:bg-violet-900/30 transition-colors">
                  <Plus className="w-4 h-4" />
                  新增地址
                </button>
              </div>
            ) : (
              <>
                {addresses.map((addr) => (
                  <div key={addr.id} className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5">
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-gray-800 dark:text-gray-100">{addr.name}</span>
                        <span className="text-sm text-gray-400">{addr.phone}</span>
                        {addr.is_default && (
                          <span className="text-xs px-1.5 py-0.5 rounded bg-violet-100 dark:bg-violet-900/30 text-violet-600 dark:text-violet-400">默认</span>
                        )}
                      </div>
                      <div className="flex items-center gap-1">
                        <button onClick={() => openEditAddr(addr)}
                          className="p-1.5 rounded-lg text-gray-400 hover:text-violet-500 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                          <Edit3 className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => handleDeleteAddr(addr.id)}
                          className="p-1.5 rounded-lg text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {addr.province} {addr.city} {addr.district} {addr.detail}
                    </p>
                  </div>
                ))}

                {!showAddrForm && (
                  <button onClick={openNewAddr}
                    className="w-full flex items-center justify-center gap-1.5 py-3 rounded-xl border-2 border-dashed border-gray-200 dark:border-gray-600 text-gray-400 hover:text-violet-500 hover:border-violet-300 text-sm font-medium transition-colors">
                    <Plus className="w-4 h-4" />
                    新增收货地址
                  </button>
                )}
              </>
            )}

            {/* Address Form */}
            {showAddrForm && (
              <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-100 dark:border-gray-700 p-5">
                <h4 className="text-sm font-semibold text-gray-800 dark:text-gray-100 mb-4">
                  {editingAddrId ? '编辑地址' : '新增地址'}
                </h4>
                <form onSubmit={handleSaveAddr} className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <input required placeholder="收货人姓名" value={addrForm.name}
                      onChange={(e) => setAddrForm((f) => ({ ...f, name: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                    <input required placeholder="手机号" value={addrForm.phone}
                      onChange={(e) => setAddrForm((f) => ({ ...f, phone: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                  </div>
                  <div className="grid grid-cols-3 gap-3">
                    <input required placeholder="省" value={addrForm.province}
                      onChange={(e) => setAddrForm((f) => ({ ...f, province: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                    <input required placeholder="市" value={addrForm.city}
                      onChange={(e) => setAddrForm((f) => ({ ...f, city: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                    <input required placeholder="区/县" value={addrForm.district}
                      onChange={(e) => setAddrForm((f) => ({ ...f, district: e.target.value }))}
                      className="px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                  </div>
                  <input required placeholder="详细地址" value={addrForm.detail}
                    onChange={(e) => setAddrForm((f) => ({ ...f, detail: e.target.value }))}
                    className="w-full px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none" />
                  <label className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <input type="checkbox" checked={addrForm.is_default}
                      onChange={(e) => setAddrForm((f) => ({ ...f, is_default: e.target.checked }))}
                      className="rounded accent-violet-500" />
                    设为默认地址
                  </label>
                  <div className="flex gap-3 pt-2">
                    <button type="submit" className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 text-white text-sm font-medium hover:from-violet-600 hover:to-purple-700 transition-all">
                      <Save className="w-4 h-4" />保存
                    </button>
                    <button type="button" onClick={() => setShowAddrForm(false)}
                      className="flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 text-sm font-medium hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors">
                      <X className="w-4 h-4" />取消
                    </button>
                  </div>
                </form>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Refund dialog */}
      {refundingOrderId && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setRefundingOrderId(null)}>
          <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 w-full max-w-sm mx-4 shadow-xl" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-gray-800 dark:text-gray-100 mb-4">申请退款</h3>
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">订单号: {refundingOrderId}</p>
            <textarea
              value={refundReason}
              onChange={(e) => setRefundReason(e.target.value)}
              placeholder="请描述退款原因（不少于5个字）"
              rows={3}
              minLength={5}
              className="w-full px-3 py-2 rounded-xl border border-gray-200 dark:border-gray-600 bg-gray-50 dark:bg-gray-700 text-sm text-gray-800 dark:text-gray-100 focus:ring-2 focus:ring-violet-500 outline-none resize-none mb-4"
            />
            <div className="flex gap-3">
              <button onClick={() => setRefundingOrderId(null)}
                className="flex-1 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 text-gray-600 dark:text-gray-400 text-sm font-medium hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
                取消
              </button>
              <button onClick={handleRefund} disabled={refundReason.trim().length < 5}
                className="flex-1 py-2.5 rounded-xl bg-orange-500 text-white text-sm font-medium hover:bg-orange-600 transition-colors disabled:opacity-40 disabled:cursor-not-allowed">
                提交申请
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-2">
      <span className="text-sm text-gray-500 dark:text-gray-400">{label}</span>
      <span className="text-sm text-gray-800 dark:text-gray-200">{value}</span>
    </div>
  );
}
