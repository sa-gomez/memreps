import { useQueryClient } from '@tanstack/react-query'
import { createContext, type ReactNode, useCallback, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken, UNAUTHORIZED_EVENT, unwrap } from './api/client'

type AuthMode = 'login' | 'register'

interface AuthContextValue {
  isAuthenticated: boolean
  signIn: (mode: AuthMode, email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setTokenState] = useState<string | null>(getToken)

  useEffect(() => {
    const onUnauthorized = () => {
      setTokenState(null)
      queryClient.clear()
    }
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
  }, [queryClient])

  const signIn = useCallback(async (mode: AuthMode, email: string, password: string) => {
    const body = { email, password }
    const result =
      mode === 'login'
        ? await api.POST('/auth/login', { body })
        : await api.POST('/auth/register', { body })
    const { token: newToken } = unwrap(result)
    setToken(newToken)
    setTokenState(newToken)
  }, [])

  const signOut = useCallback(async () => {
    try {
      await api.POST('/auth/logout')
    } catch {
      // Signing out locally still works if the API is unreachable.
    }
    setToken(null)
    setTokenState(null)
    queryClient.clear()
  }, [queryClient])

  return (
    <AuthContext.Provider value={{ isAuthenticated: token !== null, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react/only-export-components
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}
