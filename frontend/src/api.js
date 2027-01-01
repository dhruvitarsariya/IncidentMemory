
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

if (!API_BASE_URL && import.meta.env.PROD) {
  throw new Error(
    'VITE_API_BASE_URL must be configured for production.'
  )
}

const API_URL = API_BASE_URL || 'http://localhost:8000'


let csrfToken = null

export async function apiFetch(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase()

  const headers = new Headers(options.headers || {})

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  if (
    ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method) &&
    csrfToken
  ) {
    headers.set('X-CSRF-Token', csrfToken)
  }

  return fetch(`${API_URL}${path}`, {
    ...options,
    method,
    headers,
    credentials: 'include',
  })
}

async function readResponse(response) {
  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      data.detail || `Request failed with status ${response.status}`
    )
  }

  return data
}

export async function login(username, password) {
  const response = await apiFetch('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })

  const data = await readResponse(response)
  csrfToken = data.csrf_token

  return data
}

export async function getSession() {
  const response = await apiFetch('/auth/session')
  const data = await readResponse(response)

  csrfToken = data.csrf_token

  return data
}

export async function logout() {
  const response = await apiFetch('/auth/logout', {
    method: 'POST',
  })

  const data = await readResponse(response)
  csrfToken = null

  return data
}
