import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { productAPI } from '../api/client';
import type { ProductDetail as ProductDetailType } from '../types/user';
import { ArrowLeft, ShoppingCart, Minus, Plus, Tag, Package } from 'lucide-react';

const categoryIcons: Record<string, string> = {
  '数码': '💻',
  '鞋类': '👟',
  '家电': '🏠',
  '配件': '📱',
  '食品': '☕',
};

export function ProductDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [product, setProduct] = useState<ProductDetailType | null>(null);
  const [loading, setLoading] = useState(true);
  const [quantity, setQuantity] = useState(1);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    productAPI.getDetail(id)
      .then(setProduct)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  const handleBuy = () => {
    if (!product) return;
    // 跳转到结算页
    navigate('/mall/checkout', {
      state: {
        items: [{ product_id: product.id, quantity, product }],
      },
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-8 h-8 rounded-full border-2 border-violet-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (!product) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-500">
        <Package className="w-16 h-16 text-gray-300 mb-4" />
        <p>商品不存在</p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto bg-gradient-to-br from-gray-50 via-white to-violet-50">
      <div className="max-w-4xl mx-auto p-6">
        {/* Back */}
        <button
          onClick={() => navigate('/mall')}
          className="flex items-center gap-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 mb-6 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span className="text-sm">返回商城</span>
        </button>

        <div className="bg-white dark:bg-gray-800 rounded-3xl border border-gray-100 dark:border-gray-700 overflow-hidden shadow-sm">
          <div className="grid grid-cols-1 md:grid-cols-2">
            {/* Image area */}
            <div className="h-64 md:h-auto bg-gradient-to-br from-violet-100 to-purple-50 dark:from-violet-900/20 dark:to-purple-900/20 flex items-center justify-center">
              <span className="text-8xl">{categoryIcons[product.category] || '📦'}</span>
            </div>

            {/* Info area */}
            <div className="p-6 md:p-8 flex flex-col">
              <div className="flex items-center gap-2 mb-3">
                <Tag className="w-4 h-4 text-violet-400" />
                <span className="text-sm text-violet-500 dark:text-violet-400 font-medium">{product.category}</span>
              </div>

              <h1 className="text-2xl font-bold text-gray-800 dark:text-gray-100 mb-3">{product.name}</h1>

              {product.description && (
                <p className="text-sm text-gray-500 dark:text-gray-400 mb-6 leading-relaxed">{product.description}</p>
              )}

              <div className="bg-red-50 dark:bg-red-900/10 rounded-2xl p-4 mb-6">
                <span className="text-3xl font-bold text-red-500 dark:text-red-400">¥{product.price.toFixed(2)}</span>
              </div>

              <div className="flex items-center gap-2 mb-6">
                <span className={`text-sm ${product.stock > 0 ? 'text-green-600 dark:text-green-400' : 'text-red-500'}`}>
                  {product.stock > 0 ? `库存充足（${product.stock}件）` : '暂时缺货'}
                </span>
              </div>

              {/* Quantity selector */}
              <div className="flex items-center gap-3 mb-6">
                <span className="text-sm text-gray-600 dark:text-gray-400">数量</span>
                <div className="flex items-center gap-0 border border-gray-200 dark:border-gray-600 rounded-xl overflow-hidden">
                  <button
                    onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                    className="w-10 h-10 flex items-center justify-center hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    <Minus className="w-4 h-4" />
                  </button>
                  <span className="w-12 h-10 flex items-center justify-center text-sm font-medium border-x border-gray-200 dark:border-gray-600">
                    {quantity}
                  </span>
                  <button
                    onClick={() => setQuantity((q) => Math.min(product.stock, q + 1))}
                    className="w-10 h-10 flex items-center justify-center hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                  >
                    <Plus className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Buy button */}
              <button
                onClick={handleBuy}
                disabled={product.stock === 0}
                className="mt-auto w-full flex items-center justify-center gap-2 px-6 py-3.5 rounded-2xl bg-gradient-to-r from-violet-500 to-purple-600 text-white text-base font-semibold hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg hover:shadow-xl disabled:opacity-40 disabled:cursor-not-allowed"
              >
                <ShoppingCart className="w-5 h-5" />
                立即购买
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
