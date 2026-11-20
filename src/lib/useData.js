import { useEffect, useState } from "react";
import { DATA_EVENT, loadData } from "./storage.js";

// React hook: returns the saved data and refreshes when it changes.
export function useData() {
  const [data, setData] = useState(loadData);
  useEffect(() => {
    const refresh = () => setData(loadData());
    window.addEventListener(DATA_EVENT, refresh);
    window.addEventListener("storage", refresh);
    return () => {
      window.removeEventListener(DATA_EVENT, refresh);
      window.removeEventListener("storage", refresh);
    };
  }, []);
  return data;
}
