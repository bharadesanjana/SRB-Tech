import { useState, useEffect, useCallback } from 'react';
import { productService } from '../services/productService';

export const useProducts = () => {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState({ total: 0, lowStock: 0, totalValue: 0 });

  const fetchProducts = useCallback(async (params = {}) => {
    setLoading(true);
    setError(null);
    try {
      const data = await productService.getAll(params);
      setProducts(data);
      // Calculate stats
      const total = data.length;
      const lowStock = data.filter((p) => p.stock <= 10).length;
      const totalValue = data.reduce((sum, p) => sum + p.price * p.stock, 0);
      setStats({ total, lowStock, totalValue });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch products');
    } finally {
      setLoading(false);
    }
  }, []);

  const createProduct = async (data) => {
    const created = await productService.create(data);
    setProducts((prev) => [created, ...prev]);
    fetchProducts();
    return created;
  };

  const updateProduct = async (id, data) => {
    const updated = await productService.update(id, data);
    setProducts((prev) => prev.map((p) => (p._id === id ? updated : p)));
    return updated;
  };

  const deleteProduct = async (id) => {
    await productService.delete(id);
    setProducts((prev) => prev.filter((p) => p._id !== id));
    fetchProducts();
  };

  useEffect(() => {
    fetchProducts();
  }, [fetchProducts]);

  return {
    products,
    loading,
    error,
    stats,
    fetchProducts,
    createProduct,
    updateProduct,
    deleteProduct,
  };
};

export default useProducts;
