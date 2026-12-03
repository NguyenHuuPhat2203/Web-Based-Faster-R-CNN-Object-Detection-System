import { useEffect, useState } from "react";
import { messageOf } from "./api/http";
import { listModels, type ModelInfo } from "./api/models";

/** The server's model catalog. `models` is empty until loaded (or if loading failed). */
export function useModels() {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    listModels()
      .then((list) => {
        if (active) setModels(list);
      })
      .catch((err) => {
        if (active) setError(messageOf(err, "Failed to load models"));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return { models, loading, error };
}
