import { useState, useMemo } from 'react';
import {
  MdAdd, MdSearch, MdEdit, MdDelete,
  MdInventory2, MdFilterList, MdRefresh,
  MdWarningAmber, MdCheckCircle, MdRemoveCircle,
} from 'react-icons/md';
import { useProducts } from '../hooks/useProducts';
import ProductModal from '../components/ProductModal';

const categories = ['All', 'Electronics', 'Clothing', 'Accessories', 'Sports', 'Food', 'Home', 'Books', 'Other'];

/* ── Stock badge ── */
const StockBadge = ({ stock }) => {
  if (stock === 0) return (
    <span className="badge badge-red" style={{ gap: 4 }}>
      <MdRemoveCircle style={{ fontSize: 11 }} /> Out of Stock
    </span>
  );
  if (stock <= 10) return (
    <span className="badge badge-amber" style={{ gap: 4 }}>
      <MdWarningAmber style={{ fontSize: 11 }} /> Low Stock
    </span>
  );
  return (
    <span className="badge badge-emerald" style={{ gap: 4 }}>
      <MdCheckCircle style={{ fontSize: 11 }} /> In Stock
    </span>
  );
};

/* ── Empty state ── */
const EmptyState = ({ onAdd, search }) => (
  <div style={{
    display: 'flex', flexDirection: 'column', alignItems: 'center',
    justifyContent: 'center', padding: '64px 24px', textAlign: 'center',
  }}>
    <div className="animate-float" style={{
      width: 72, height: 72, borderRadius: 22,
      background: 'rgba(30,41,59,.6)', border: '1px solid #1e293b',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      marginBottom: 20,
    }}>
      <MdInventory2 style={{ color: '#334155', fontSize: 32 }} />
    </div>
    <h3 style={{ color: '#e2e8f0', fontSize: 18, fontWeight: 700, marginBottom: 8 }}>
      {search ? `No results for "${search}"` : 'No products yet'}
    </h3>
    <p style={{ color: '#475569', fontSize: 14, marginBottom: 24, maxWidth: 280 }}>
      {search ? 'Try a different search term or category filter.' : 'Add your first product to start managing your inventory.'}
    </p>
    {!search && (
      <button className="btn btn-primary" onClick={onAdd}>
        <MdAdd style={{ fontSize: 17 }} /> Add First Product
      </button>
    )}
  </div>
);

/* ── Stat pill ── */
const Pill = ({ label, value, color }) => (
  <div style={{
    display: 'flex', flexDirection: 'column', alignItems: 'center',
    padding: '12px 20px', borderRadius: 12,
    background: 'rgba(30,41,59,.4)', border: '1px solid #1e293b',
    minWidth: 100,
  }}>
    <span style={{ color, fontSize: 22, fontWeight: 800, lineHeight: 1 }}>{value}</span>
    <span style={{ color: '#475569', fontSize: 11.5, fontWeight: 600, marginTop: 4, textTransform: 'uppercase', letterSpacing: '.05em' }}>{label}</span>
  </div>
);

/* ── Main ── */
const ProductsPage = () => {
  const { products, loading, createProduct, updateProduct, deleteProduct, fetchProducts } = useProducts();
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('All');
  const [modalOpen, setModalOpen] = useState(false);
  const [editProduct, setEditProduct] = useState(null);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const filtered = useMemo(() => products.filter(p => {
    const q = search.toLowerCase();
    return (p.name?.toLowerCase().includes(q) || p.category?.toLowerCase().includes(q))
      && (catFilter === 'All' || p.category === catFilter);
  }), [products, search, catFilter]);

  const stats = useMemo(() => ({
    total: products.length,
    lowStock: products.filter(p => p.stock <= 10 && p.stock > 0).length,
    outOfStock: products.filter(p => p.stock === 0).length,
    value: products.reduce((s, p) => s + (p.price * p.stock), 0),
  }), [products]);

  const openAdd = () => { setEditProduct(null); setModalOpen(true); };
  const openEdit = (p) => { setEditProduct(p); setModalOpen(true); };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this product?')) return;
    setDeletingId(id);
    try { await deleteProduct(id); } catch { alert('Failed to delete.'); } finally { setDeletingId(null); }
  };

  const handleSave = async (data) => {
    setSaving(true);
    try {
      editProduct ? await updateProduct(editProduct._id, data) : await createProduct(data);
      setModalOpen(false);
    } catch { alert('Failed to save product.'); } finally { setSaving(false); }
  };

  return (
    <div className="animate-fade-up" style={{ maxWidth: 1200, margin: '0 auto' }}>
      {/* ── Header ── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h1 style={{ color: '#f8fafc', fontSize: 22, fontWeight: 800, marginBottom: 4 }}>Product Inventory</h1>
          <p style={{ color: '#475569', fontSize: 13 }}>{products.length} products across all categories</p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn btn-ghost" onClick={() => fetchProducts()}>
            <MdRefresh style={{ fontSize: 16, animation: loading ? 'spin 1s linear infinite' : 'none' }} />
            Refresh
          </button>
          <button className="btn btn-primary" id="add-product-btn" onClick={openAdd}>
            <MdAdd style={{ fontSize: 17 }} /> Add Product
          </button>
        </div>
      </div>

      {/* ── Stat pills ── */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
        <Pill label="Total"       value={stats.total}      color="#818cf8" />
        <Pill label="Low Stock"   value={stats.lowStock}   color="#fbbf24" />
        <Pill label="Out of Stock" value={stats.outOfStock} color="#f87171" />
        <Pill label="Est. Value"
          value={'₹' + (stats.value >= 1000 ? (stats.value / 1000).toFixed(1) + 'k' : stats.value.toFixed(0))}
          color="#34d399"
        />
      </div>

      {/* ── Filters ── */}
      <div style={{
        background: '#0f172a', border: '1px solid #1e293b', borderRadius: 14,
        padding: '14px 16px', marginBottom: 16,
        display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap',
      }}>
        {/* Search */}
        <div style={{ position: 'relative', flex: 1, minWidth: 200 }}>
          <MdSearch style={{ position: 'absolute', left: 11, top: '50%', transform: 'translateY(-50%)', color: '#475569', fontSize: 17, pointerEvents: 'none' }} />
          <input
            className="input"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search products by name or category..."
            style={{ paddingLeft: 36, background: '#0d1117' }}
          />
        </div>
        {/* Category pills */}
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {categories.map(c => (
            <button
              key={c}
              onClick={() => setCatFilter(c)}
              style={{
                padding: '5px 12px', borderRadius: 8, fontSize: 12, fontWeight: 600,
                cursor: 'pointer', border: 'none', transition: 'all .15s',
                background: catFilter === c ? '#6366f1' : 'rgba(30,41,59,.6)',
                color: catFilter === c ? '#fff' : '#64748b',
                boxShadow: catFilter === c ? '0 4px 12px rgba(99,102,241,.3)' : 'none',
              }}
            >{c}</button>
          ))}
        </div>
      </div>

      {/* ── Table card ── */}
      <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 16, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: 48, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 32, height: 32, border: '2.5px solid #1e293b', borderTopColor: '#6366f1', borderRadius: '50%' }} className="animate-spin" />
            <span style={{ color: '#475569', fontSize: 13 }}>Loading products...</span>
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState onAdd={openAdd} search={search} />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Category</th>
                  <th>Price</th>
                  <th>Stock</th>
                  <th>Value</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((p, idx) => (
                  <tr key={p._id} className="animate-fade-up" style={{ animationDelay: `${idx * 30}ms` }}>
                    {/* Product */}
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                        <div style={{
                          width: 38, height: 38, borderRadius: 10, flexShrink: 0,
                          background: p.image ? 'transparent' : 'rgba(30,41,59,.8)',
                          border: '1px solid #1e293b',
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                          overflow: 'hidden',
                        }}>
                          {p.image
                            ? <img src={p.image} alt={p.name} style={{ width: '100%', height: '100%', objectFit: 'cover' }} onError={e => e.target.style.display = 'none'} />
                            : <MdInventory2 style={{ color: '#334155', fontSize: 18 }} />
                          }
                        </div>
                        <div>
                          <p style={{ color: '#e2e8f0', fontSize: 13.5, fontWeight: 600, marginBottom: 2 }}>{p.name}</p>
                          <p style={{ color: '#475569', fontSize: 11.5 }}>{p.material !== 'N/A' ? p.material : p.description?.slice(0, 30) || '—'}</p>
                        </div>
                      </div>
                    </td>
                    {/* Category */}
                    <td><span className="badge badge-slate">{p.category}</span></td>
                    {/* Price */}
                    <td><span style={{ color: '#f8fafc', fontWeight: 700, fontSize: 14 }}>₹{parseFloat(p.price || 0).toFixed(2)}</span></td>
                    {/* Stock */}
                    <td>
                      <span style={{ color: p.stock <= 10 ? '#fbbf24' : '#e2e8f0', fontWeight: 600, fontSize: 14 }}>
                        {p.stock}
                      </span>
                    </td>
                    {/* Value */}
                    <td style={{ color: '#64748b', fontSize: 13 }}>
                      ₹{(p.price * p.stock).toFixed(0)}
                    </td>
                    {/* Status */}
                    <td><StockBadge stock={p.stock} /></td>
                    {/* Actions */}
                    <td>
                      <div style={{ display: 'flex', gap: 4, opacity: 0 }} className="row-actions"
                        onMouseEnter={e => e.currentTarget.style.opacity = 1}
                      >
                        <button
                          className="btn-icon"
                          id={`edit-${p._id}`}
                          onClick={() => openEdit(p)}
                          style={{ background: 'rgba(99,102,241,.1)', color: '#818cf8' }}
                          onMouseEnter={e => e.currentTarget.style.background = 'rgba(99,102,241,.2)'}
                          onMouseLeave={e => e.currentTarget.style.background = 'rgba(99,102,241,.1)'}
                          title="Edit"
                        >
                          <MdEdit style={{ fontSize: 15 }} />
                        </button>
                        <button
                          className="btn-icon"
                          id={`delete-${p._id}`}
                          onClick={() => handleDelete(p._id)}
                          disabled={deletingId === p._id}
                          style={{ background: 'rgba(239,68,68,.08)', color: '#f87171' }}
                          onMouseEnter={e => e.currentTarget.style.background = 'rgba(239,68,68,.18)'}
                          onMouseLeave={e => e.currentTarget.style.background = 'rgba(239,68,68,.08)'}
                          title="Delete"
                        >
                          {deletingId === p._id
                            ? <span style={{ width: 12, height: 12, border: '1.5px solid #f87171', borderTopColor: 'transparent', borderRadius: '50%' }} className="animate-spin" />
                            : <MdDelete style={{ fontSize: 15 }} />
                          }
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Table footer */}
        {!loading && filtered.length > 0 && (
          <div style={{
            padding: '12px 20px', borderTop: '1px solid #1e293b',
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          }}>
            <span style={{ color: '#475569', fontSize: 12 }}>
              Showing <strong style={{ color: '#94a3b8' }}>{filtered.length}</strong> of <strong style={{ color: '#94a3b8' }}>{products.length}</strong> products
            </span>
            {(search || catFilter !== 'All') && (
              <button className="btn btn-ghost" onClick={() => { setSearch(''); setCatFilter('All'); }} style={{ fontSize: 12, padding: '4px 10px' }}>
                Clear filters
              </button>
            )}
          </div>
        )}
      </div>

      {/* Modal */}
      <ProductModal isOpen={modalOpen} onClose={() => setModalOpen(false)} onSubmit={handleSave} editProduct={editProduct} loading={saving} />

      {/* Hover reveal for action buttons */}
      <style>{`
        tbody tr:hover .row-actions { opacity: 1 !important; }
      `}</style>
    </div>
  );
};

export default ProductsPage;
