import { useState, useEffect } from 'react';
import { MdClose, MdInventory2, MdSave } from 'react-icons/md';

const CATEGORIES = ['Electronics', 'Clothing', 'Accessories', 'Sports', 'Food', 'Home', 'Books', 'Other'];
const MATERIALS  = ['Cotton', 'Polyester', 'Leather', 'Metal', 'Plastic', 'Wood', 'Glass', 'Rubber', 'N/A'];
const BLANK = { name: '', price: '', stock: '', category: 'Electronics', material: 'N/A', description: '', image: '' };

const Field = ({ label, children }) => (
  <div>
    <label className="label">{label}</label>
    {children}
  </div>
);

const ProductModal = ({ isOpen, onClose, onSubmit, editProduct, loading }) => {
  const [form, setForm] = useState(BLANK);

  useEffect(() => {
    setForm(editProduct ? {
      name:        editProduct.name        || '',
      price:       editProduct.price?.toString() || '',
      stock:       editProduct.stock?.toString() || '',
      category:    editProduct.category    || 'Electronics',
      material:    editProduct.material    || 'N/A',
      description: editProduct.description || '',
      image:       editProduct.image       || '',
    } : BLANK);
  }, [editProduct, isOpen]);

  const set = ({ target: { name, value } }) => setForm(p => ({ ...p, [name]: value }));

  const handleSubmit = e => {
    e.preventDefault();
    onSubmit({ ...form, price: parseFloat(form.price) || 0, stock: parseInt(form.stock, 10) || 0 });
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 100,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16,
    }}>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{
          position: 'absolute', inset: 0,
          background: 'rgba(2,6,23,.85)',
          backdropFilter: 'blur(8px)',
          animation: 'fadeIn .2s ease',
        }}
      />

      {/* Modal */}
      <div
        className="animate-scale-in"
        style={{
          position: 'relative', width: '100%', maxWidth: 500,
          background: '#0f172a', border: '1px solid #1e293b',
          borderRadius: 20,
          boxShadow: '0 32px 80px rgba(0,0,0,.7)',
          overflow: 'hidden',
        }}
      >
        {/* Top accent */}
        <div style={{ height: 3, background: 'linear-gradient(90deg,#6366f1,#8b5cf6,#06b6d4)' }} />

        {/* Header */}
        <div style={{
          padding: '20px 24px', borderBottom: '1px solid #1e293b',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              width: 38, height: 38, borderRadius: 11,
              background: 'linear-gradient(135deg,rgba(99,102,241,.2),rgba(139,92,246,.15))',
              border: '1px solid rgba(99,102,241,.25)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <MdInventory2 style={{ color: '#818cf8', fontSize: 19 }} />
            </div>
            <div>
              <h2 style={{ color: '#f8fafc', fontSize: 15, fontWeight: 700 }}>
                {editProduct ? 'Edit Product' : 'New Product'}
              </h2>
              <p style={{ color: '#475569', fontSize: 12 }}>
                {editProduct ? 'Update product details' : 'Fill in the product information'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="btn-icon"
            style={{ background: 'rgba(30,41,59,.6)', border: '1px solid #1e293b' }}
          >
            <MdClose style={{ fontSize: 16 }} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit}>
          <div style={{ padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 14, maxHeight: '65vh', overflowY: 'auto' }}>
            {/* Name */}
            <Field label="Product Name *">
              <input name="name" value={form.name} onChange={set} className="input" placeholder="e.g. Wireless Headphones" required />
            </Field>

            {/* Price + Stock */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <Field label="Price (USD) *">
                <input name="price" type="number" step="0.01" min="0" value={form.price} onChange={set} className="input" placeholder="0.00" required />
              </Field>
              <Field label="Stock Qty *">
                <input name="stock" type="number" min="0" value={form.stock} onChange={set} className="input" placeholder="0" required />
              </Field>
            </div>

            {/* Category + Material */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <Field label="Category">
                <select name="category" value={form.category} onChange={set} className="input">
                  {CATEGORIES.map(c => <option key={c}>{c}</option>)}
                </select>
              </Field>
              <Field label="Material">
                <select name="material" value={form.material} onChange={set} className="input">
                  {MATERIALS.map(m => <option key={m}>{m}</option>)}
                </select>
              </Field>
            </div>

            {/* Image URL */}
            <Field label="Image URL">
              <input name="image" value={form.image} onChange={set} className="input" placeholder="https://..." />
            </Field>

            {/* Description */}
            <Field label="Description">
              <textarea name="description" value={form.description} onChange={set} className="input" placeholder="Product description..." rows={3} style={{ resize: 'vertical', minHeight: 72 }} />
            </Field>
          </div>

          {/* Footer */}
          <div style={{
            padding: '16px 24px', borderTop: '1px solid #1e293b',
            display: 'flex', gap: 10, justifyContent: 'flex-end',
            background: 'rgba(13,17,23,.4)',
          }}>
            <button type="button" onClick={onClose} className="btn btn-ghost">Cancel</button>
            <button type="submit" disabled={loading} className="btn btn-primary" id="save-product-btn">
              {loading ? (
                <>
                  <span style={{ width: 14, height: 14, border: '2px solid rgba(255,255,255,.3)', borderTopColor: '#fff', borderRadius: '50%' }} className="animate-spin" />
                  Saving…
                </>
              ) : (
                <><MdSave style={{ fontSize: 15 }} /> {editProduct ? 'Update' : 'Add Product'}</>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default ProductModal;
