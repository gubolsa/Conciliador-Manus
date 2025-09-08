import { useState, useRef } from 'react'
import { Button } from '@/components/ui/button.jsx'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card.jsx'
import { Alert, AlertDescription } from '@/components/ui/alert.jsx'
import { Badge } from '@/components/ui/badge.jsx'
import { Separator } from '@/components/ui/separator.jsx'
import { Progress } from '@/components/ui/progress.jsx'
import { Upload, FileText, CreditCard, Calculator, CheckCircle, XCircle, AlertCircle } from 'lucide-react'
import './App.css'

function App() {
  const [faturaFile, setFaturaFile] = useState(null)
  const [mobillsFile, setMobillsFile] = useState(null)
  const [faturaData, setFaturaData] = useState(null)
  const [mobillsData, setMobillsData] = useState(null)
  const [conciliacaoResult, setConciliacaoResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [uploadProgress, setUploadProgress] = useState(0)

  const faturaInputRef = useRef(null)
  const mobillsInputRef = useRef(null)

  const handleFileUpload = async (file, type) => {
    setLoading(true)
    setError('')
    setUploadProgress(0)

    const formData = new FormData()
    formData.append('arquivo', file)

    try {
      const endpoint = type === 'fatura' ? '/api/upload-fatura' : '/api/upload-mobills'
      
      // Simula progresso de upload
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90))
      }, 100)

      const response = await fetch(endpoint, {
        method: 'POST',
        body: formData
      })

      clearInterval(progressInterval)
      setUploadProgress(100)

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.erro || 'Erro no upload')
      }

      if (type === 'fatura') {
        setFaturaData(data)
      } else {
        setMobillsData(data)
      }

      setTimeout(() => setUploadProgress(0), 1000)
    } catch (err) {
      setError(`Erro ao fazer upload do ${type}: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleConciliacao = async () => {
    if (!faturaData || !mobillsData) {
      setError('É necessário carregar tanto a fatura quanto o relatório do Mobills')
      return
    }

    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/conciliar', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          fatura_id: faturaData.fatura_id,
          relatorio_id: mobillsData.relatorio_id,
          tolerancia_valor: 0.01,
          tolerancia_dias: 3,
          similaridade_minima: 0.6
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.erro || 'Erro na conciliação')
      }

      setConciliacaoResult(data)
    } catch (err) {
      setError(`Erro na conciliação: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL'
    }).format(value)
  }

  const resetSystem = () => {
    setFaturaFile(null)
    setMobillsFile(null)
    setFaturaData(null)
    setMobillsData(null)
    setConciliacaoResult(null)
    setError('')
    if (faturaInputRef.current) faturaInputRef.current.value = ''
    if (mobillsInputRef.current) mobillsInputRef.current.value = ''
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Sistema de Conciliação Financeira
          </h1>
          <p className="text-lg text-gray-600">
            Concilie suas faturas de cartão de crédito com relatórios do Mobills
          </p>
        </div>

        {/* Error Alert */}
        {error && (
          <Alert className="mb-6 border-red-200 bg-red-50">
            <AlertCircle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-800">{error}</AlertDescription>
          </Alert>
        )}

        {/* Upload Progress */}
        {uploadProgress > 0 && (
          <Card className="mb-6">
            <CardContent className="pt-6">
              <div className="flex items-center space-x-4">
                <Upload className="h-5 w-5 text-blue-600" />
                <div className="flex-1">
                  <Progress value={uploadProgress} className="w-full" />
                </div>
                <span className="text-sm text-gray-600">{uploadProgress}%</span>
              </div>
            </CardContent>
          </Card>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Upload Fatura */}
          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <CreditCard className="h-5 w-5 text-blue-600" />
                <span>Fatura do Cartão de Crédito</span>
              </CardTitle>
              <CardDescription>
                Faça upload da sua fatura em formato PDF, CSV, XLS ou XLSX
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-blue-400 transition-colors">
                  <input
                    ref={faturaInputRef}
                    type="file"
                    accept=".pdf,.csv,.xls,.xlsx"
                    onChange={(e) => {
                      const file = e.target.files[0]
                      setFaturaFile(file)
                      if (file) handleFileUpload(file, 'fatura')
                    }}
                    className="hidden"
                    id="fatura-upload"
                  />
                  <label htmlFor="fatura-upload" className="cursor-pointer">
                    <Upload className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                    <p className="text-sm text-gray-600">
                      Clique para selecionar ou arraste o arquivo aqui
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      PDF, CSV, XLS, XLSX (máx. 16MB)
                    </p>
                  </label>
                </div>

                {faturaData && (
                  <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <CheckCircle className="h-4 w-4 text-green-600" />
                      <span className="text-sm font-medium text-green-800">
                        Arquivo processado com sucesso
                      </span>
                    </div>
                    <div className="text-sm text-green-700">
                      <p><strong>Arquivo:</strong> {faturaData.nome_arquivo}</p>
                      <p><strong>Total:</strong> {formatCurrency(faturaData.valor_total)}</p>
                      <p><strong>Transações:</strong> {faturaData.total_transacoes}</p>
                    </div>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Upload Mobills */}
          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <FileText className="h-5 w-5 text-green-600" />
                <span>Relatório do Mobills</span>
              </CardTitle>
              <CardDescription>
                Faça upload do seu relatório do Mobills em formato PDF, CSV, XLS ou XLSX
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-green-400 transition-colors">
                  <input
                    ref={mobillsInputRef}
                    type="file"
                    accept=".pdf,.csv,.xls,.xlsx"
                    onChange={(e) => {
                      const file = e.target.files[0]
                      setMobillsFile(file)
                      if (file) handleFileUpload(file, 'mobills')
                    }}
                    className="hidden"
                    id="mobills-upload"
                  />
                  <label htmlFor="mobills-upload" className="cursor-pointer">
                    <Upload className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                    <p className="text-sm text-gray-600">
                      Clique para selecionar ou arraste o arquivo aqui
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      PDF, CSV, XLS, XLSX (máx. 16MB)
                    </p>
                  </label>
                </div>

                {mobillsData && (
                  <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <CheckCircle className="h-4 w-4 text-green-600" />
                      <span className="text-sm font-medium text-green-800">
                        Arquivo processado com sucesso
                      </span>
                    </div>
                    <div className="text-sm text-green-700">
                      <p><strong>Arquivo:</strong> {mobillsData.nome_arquivo}</p>
                      <p><strong>Total:</strong> {formatCurrency(mobillsData.valor_total)}</p>
                      <p><strong>Transações:</strong> {mobillsData.total_transacoes}</p>
                    </div>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Resumo dos Totais */}
        {(faturaData || mobillsData) && (
          <Card className="mb-8">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Calculator className="h-5 w-5 text-purple-600" />
                <span>Resumo dos Valores</span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <p className="text-sm text-gray-600 mb-1">Total da Fatura</p>
                  <p className="text-2xl font-bold text-blue-600">
                    {faturaData ? formatCurrency(faturaData.valor_total) : 'R$ 0,00'}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-sm text-gray-600 mb-1">Total do Mobills</p>
                  <p className="text-2xl font-bold text-green-600">
                    {mobillsData ? formatCurrency(mobillsData.valor_total) : 'R$ 0,00'}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-sm text-gray-600 mb-1">Diferença</p>
                  <p className={`text-2xl font-bold ${
                    faturaData && mobillsData 
                      ? (faturaData.valor_total - mobillsData.valor_total) === 0 
                        ? 'text-green-600' 
                        : 'text-red-600'
                      : 'text-gray-400'
                  }`}>
                    {faturaData && mobillsData 
                      ? formatCurrency(faturaData.valor_total - mobillsData.valor_total)
                      : 'R$ 0,00'
                    }
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Botão de Conciliação */}
        {faturaData && mobillsData && !conciliacaoResult && (
          <div className="text-center mb-8">
            <Button 
              onClick={handleConciliacao}
              disabled={loading}
              size="lg"
              className="bg-purple-600 hover:bg-purple-700 text-white px-8 py-3"
            >
              {loading ? 'Processando...' : 'Realizar Conciliação'}
            </Button>
          </div>
        )}

        {/* Resultados da Conciliação */}
        {conciliacaoResult && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <CheckCircle className="h-5 w-5 text-green-600" />
                  <span>Resultado da Conciliação</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                  <div className="text-center">
                    <p className="text-sm text-gray-600 mb-1">Percentual de Conciliação</p>
                    <p className="text-2xl font-bold text-green-600">
                      {conciliacaoResult.resumo.percentual_conciliacao.toFixed(1)}%
                    </p>
                  </div>
                  <div className="text-center">
                    <p className="text-sm text-gray-600 mb-1">Transações Conciliadas</p>
                    <p className="text-2xl font-bold text-blue-600">
                      {conciliacaoResult.resumo.transacoes_conciliadas}
                    </p>
                  </div>
                  <div className="text-center">
                    <p className="text-sm text-gray-600 mb-1">Não Conciliadas (Fatura)</p>
                    <p className="text-2xl font-bold text-orange-600">
                      {conciliacaoResult.resumo.transacoes_nao_conciliadas_fatura}
                    </p>
                  </div>
                  <div className="text-center">
                    <p className="text-sm text-gray-600 mb-1">Não Conciliadas (Mobills)</p>
                    <p className="text-2xl font-bold text-red-600">
                      {conciliacaoResult.resumo.transacoes_nao_conciliadas_mobills}
                    </p>
                  </div>
                </div>

                <Separator className="my-6" />

                {/* Transações Conciliadas */}
                {conciliacaoResult.detalhes.conciliadas.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-green-700 mb-3 flex items-center">
                      <CheckCircle className="h-5 w-5 mr-2" />
                      Transações Conciliadas ({conciliacaoResult.detalhes.conciliadas.length})
                    </h3>
                    <div className="space-y-2 max-h-60 overflow-y-auto">
                      {conciliacaoResult.detalhes.conciliadas.map((item, index) => (
                        <div key={index} className="bg-green-50 border border-green-200 rounded-lg p-3">
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
                            <div>
                              <p className="font-medium text-green-800">Fatura:</p>
                              <p className="text-green-700">{item.fatura.descricao}</p>
                              <p className="text-green-600">{formatCurrency(item.fatura.valor)}</p>
                            </div>
                            <div>
                              <p className="font-medium text-green-800">Mobills:</p>
                              <p className="text-green-700">{item.mobills.descricao}</p>
                              <p className="text-green-600">{formatCurrency(item.mobills.valor)}</p>
                            </div>
                          </div>
                          <div className="mt-2 flex items-center space-x-4">
                            <Badge variant="secondary" className="text-xs">
                              Similaridade: {(item.score_similaridade * 100).toFixed(0)}%
                            </Badge>
                            {item.diferenca_valor > 0 && (
                              <Badge variant="outline" className="text-xs">
                                Diferença: {formatCurrency(item.diferenca_valor)}
                              </Badge>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Transações Não Conciliadas da Fatura */}
                {conciliacaoResult.detalhes.nao_conciliadas_fatura.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-orange-700 mb-3 flex items-center">
                      <XCircle className="h-5 w-5 mr-2" />
                      Não Conciliadas - Fatura ({conciliacaoResult.detalhes.nao_conciliadas_fatura.length})
                    </h3>
                    <div className="space-y-2 max-h-60 overflow-y-auto">
                      {conciliacaoResult.detalhes.nao_conciliadas_fatura.map((item, index) => (
                        <div key={index} className="bg-orange-50 border border-orange-200 rounded-lg p-3">
                          <div className="text-sm">
                            <p className="font-medium text-orange-800">{item.descricao}</p>
                            <p className="text-orange-600">{formatCurrency(item.valor)}</p>
                            {item.data_transacao && (
                              <p className="text-orange-500 text-xs">
                                {new Date(item.data_transacao).toLocaleDateString('pt-BR')}
                              </p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Transações Não Conciliadas do Mobills */}
                {conciliacaoResult.detalhes.nao_conciliadas_mobills.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-red-700 mb-3 flex items-center">
                      <XCircle className="h-5 w-5 mr-2" />
                      Não Conciliadas - Mobills ({conciliacaoResult.detalhes.nao_conciliadas_mobills.length})
                    </h3>
                    <div className="space-y-2 max-h-60 overflow-y-auto">
                      {conciliacaoResult.detalhes.nao_conciliadas_mobills.map((item, index) => (
                        <div key={index} className="bg-red-50 border border-red-200 rounded-lg p-3">
                          <div className="text-sm">
                            <p className="font-medium text-red-800">{item.descricao}</p>
                            <p className="text-red-600">{formatCurrency(item.valor)}</p>
                            {item.data_transacao && (
                              <p className="text-red-500 text-xs">
                                {new Date(item.data_transacao).toLocaleDateString('pt-BR')}
                              </p>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Botão para Nova Conciliação */}
            <div className="text-center">
              <Button 
                onClick={resetSystem}
                variant="outline"
                size="lg"
                className="px-8 py-3"
              >
                Nova Conciliação
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default App

