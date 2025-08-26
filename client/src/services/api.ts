/**
 * API服务层 - 处理所有后端API调用
 * 包括JWT认证、错误处理和数据转换
 */

interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  pagination?: {
    page: number;
    per_page: number;
    total: number;
    total_pages: number;
  };
}

interface DesignSteelApiData {
  id: string;
  name?: string;
  specification?: string;
  cross_section?: number;
  length: number;
  quantity: number;
  task_id?: string;
  created_at?: string;
  updated_at?: string;
}

class ApiService {
  private baseURL = 'http://localhost:5000';
  private token: string | null = null;

  constructor() {
    // 从localStorage恢复token
    this.token = localStorage.getItem('jwt_token');
  }

  /**
   * 设置JWT token
   */
  setToken(token: string) {
    this.token = token;
    localStorage.setItem('jwt_token', token);
  }

  /**
   * 清除JWT token
   */
  clearToken() {
    this.token = null;
    localStorage.removeItem('jwt_token');
  }

  /**
   * 获取请求头
   */
  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    return headers;
  }

  /**
   * 通用API请求方法
   */
  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const url = `${this.baseURL}${endpoint}`;
    const config: RequestInit = {
      ...options,
      headers: {
        ...this.getHeaders(),
        ...options.headers,
      },
    };

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error(`API请求失败 [${endpoint}]:`, error);
      throw error;
    }
  }

  /**
   * 用户登录
   */
  async login(username: string, password: string): Promise<ApiResponse<any>> {
    const response = await this.request<any>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });

    if (response.success && response.data.access_token) {
      this.setToken(response.data.access_token);
    }

    return response;
  }

  /**
   * 检查健康状态
   */
  async checkHealth(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseURL}/api/health`);
      return response.ok;
    } catch {
      return false;
    }
  }

  /**
   * 获取设计钢材列表
   */
  async getDesignSteels(params: {
    page?: number;
    per_page?: number;
    search?: string;
  } = {}): Promise<ApiResponse<DesignSteelApiData[]>> {
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.per_page) queryParams.append('per_page', Math.min(params.per_page, 100).toString());
    if (params.search) queryParams.append('search', params.search);

    const endpoint = `/api/design-steels${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    return this.request<DesignSteelApiData[]>(endpoint);
  }

  /**
   * 获取模块钢材列表
   */
  async getModuleSteels(params: {
    page?: number;
    per_page?: number;
  } = {}): Promise<ApiResponse<any[]>> {
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.per_page) queryParams.append('per_page', Math.min(params.per_page, 100).toString());

    const endpoint = `/api/module-steels${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    return this.request<any[]>(endpoint);
  }

  /**
   * 获取钢材统计信息
   */
  async getSteelStatistics(): Promise<ApiResponse<any>> {
    return this.request<any>('/api/steel/statistics');
  }

  /**
   * 自动登录（使用默认凭据）
   */
  async autoLogin(): Promise<boolean> {
    try {
      // 如果已有token，先验证是否有效
      if (this.token) {
        const healthCheck = await this.checkHealth();
        if (healthCheck) {
          // 尝试获取数据来验证token
          try {
            await this.getDesignSteels({ per_page: 1 });
            return true; // token有效
          } catch {
            // token无效，清除并重新登录
            this.clearToken();
          }
        }
      }

      // 使用默认凭据登录
      const loginResult = await this.login('admin', 'admin123');
      return loginResult.success;
    } catch (error) {
      console.error('自动登录失败:', error);
      return false;
    }
  }
}

// 创建单例实例
export const apiService = new ApiService();

// 数据转换工具
export const convertApiDataToFrontend = {
  /**
   * 转换设计钢材数据格式
   */
  designSteel: (apiData: DesignSteelApiData) => ({
    id: apiData.id?.toString() || Math.random().toString(36).substr(2, 9),
    length: apiData.length || 0,
    quantity: apiData.quantity || 1,
    crossSection: apiData.cross_section || 0,
    componentNumber: apiData.name || '',
    specification: apiData.specification || '',
    partNumber: apiData.task_id || ''
  })
};

export default apiService;