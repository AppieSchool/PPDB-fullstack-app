export function getErrorMessage(error: unknown, fallback = "Something went wrong."): string {
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}

/**
 * Helper to submit sensitive profile changes (e.g., name, email) that require password verification.
 * 
 * @param {string} endpoint - The API endpoint to call.
 * @param {Record<string, string>} payload - The request body.
 * @param {string} fallbackMessage - Default error message if the API returns a non-specific failure.
 * @returns {Promise<void>} Resolves on success, throws on failure.
 */
export async function submitProfileChange(
  endpoint: string,
  payload: Record<string, string>,
  fallbackMessage: string,
): Promise<void> {
  const res = await fetch(endpoint, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${localStorage.getItem("token")}`,
    },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const data = (await res.json()) as { error?: string };
    throw new Error(data.error || fallbackMessage);
  }
}
