import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

const client = axios.create({ baseURL: BASE_URL });

export const api = {
  get: async (path: string) => {
    const res = await client.get(path);
    return res.data;
  },
  post: async (path: string, body?: unknown) => {
    const res = await client.post(path, body);
    return res.data;
  },
};
