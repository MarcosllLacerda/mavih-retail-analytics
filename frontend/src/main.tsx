import { type FormEvent, type ReactNode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Activity, ArrowDownToLine, ArrowLeft, ArrowRight, ArrowUpRight, BarChart3, BookOpen,
  CalendarDays, ChevronDown, CircleDollarSign, Database, Filter, Gauge, Layers3,
  LineChart, Menu, Package, ShoppingBag, Tags, Truck, Users, X,
} from 'lucide-react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart as ChartLines, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import './style.css'

type Cell = string | number | boolean | null
type Row = Record<string, Cell>
type Filters = { start: string; end: string; state: string; category: string }
type Options = { source: string; start: string; end: string; states: string[];
  categories: { value: string; label: string }[] }
type Page = { rows: Row[]; has_next: boolean; summary?: Row[]; clustering?: { k: number; silhouette: number } }
type Executive = { kpis: Row; series: Row[]; categories: Row[]; regions: Row[] }
type Forecast = { history: Row[]; projections: Row[]; metrics: Row[]; model: string | null; trend?: number; holdout: Row[]; holdout_start: string | null; holdout_end: string | null }
type Logistics = { summary: Row; regions: Row[]; categories: Row[]; distribution: Row[] }
type Basket = { transactions: number; multicategory: number; multi_item: number; rules: Row[] }
type Column = [string, string, ((value: Cell) => ReactNode)?]

const blank: Filters = { start: '', end: '', state: '', category: '' }
const navigation = [
  { id: 'executive', label: 'Visão executiva', icon: Gauge, group: 'COMERCIAL' },
  { id: 'sales', label: 'Vendas', icon: ShoppingBag, group: 'COMERCIAL' },
  { id: 'products', label: 'Produtos', icon: Tags, group: 'COMERCIAL' },
  { id: 'customers', label: 'Clientes', icon: Users, group: 'COMERCIAL' },
  { id: 'segmentation', label: 'Segmentação', icon: Layers3, group: 'ANÁLISES' },
  { id: 'forecast', label: 'Previsão de demanda', icon: LineChart, group: 'ANÁLISES' },
  { id: 'inventory', label: 'Estoque simulado', icon: Package, group: 'BUSINESS SIMULATION' },
  { id: 'finance', label: 'Simulação financeira', icon: CircleDollarSign, group: 'BUSINESS SIMULATION' },
  { id: 'logistics', label: 'Logística', icon: Truck, group: 'OPERAÇÕES' },
  { id: 'quality', label: 'Qualidade dos dados', icon: Database, group: 'RECURSOS' },
  { id: 'methodology', label: 'Metodologia', icon: BookOpen, group: 'RECURSOS' },
  { id: 'export', label: 'Exportação', icon: ArrowDownToLine, group: 'RECURSOS' },
]

const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const compact = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
const percent = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 1 })
const number = (value: Cell) => value == null ? '—' : decimal.format(Number(value))
const money = (value: Cell) => value == null ? '—' : brl.format(Number(value))
const pct = (value: Cell) => value == null ? '—' : percent.format(Number(value))
const text = (value: Cell) => value == null ? '—' : String(value)
const dateLabel = (value: Cell) => value ? String(value).slice(0, 10).split('-').reverse().join('/') : '—'
const monthLabel = (value: Cell) => new Intl.DateTimeFormat('pt-BR', { month: 'short', year: '2-digit',
  timeZone: 'UTC' }).format(new Date(String(value))).replace('.', '').replace(' de ', '/')
const categoryLabel = (value: Cell) => text(value).replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())

function requestUrl(path: string, filters: Filters) {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value))
  return query.size ? path + (path.includes('?') ? '&' : '?') + query : path
}

function useData<T>(url: string) {
  const [request, setRequest] = useState(0)
  const [result, setResult] = useState<{ key: string; data?: T; error?: string }>({ key: '' })
  const key = url + '|' + request
  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { signal: controller.signal }).then(async response => {
      if (!response.ok) {
        const body = await response.json().catch(() => ({}))
        throw new Error(typeof body.detail === 'string' ? body.detail :
          'Não foi possível consultar os dados. Confira os filtros e tente novamente.')
      }
      return response.json() as Promise<T>
    }).then(data => setResult({ key, data })).catch((err: Error) => {
      if (!controller.signal.aborted) setResult({ key, error: err.message })
    })
    return () => controller.abort()
  }, [url, key])
  return { ...(result.key === key ? result : {}), retry: () => setRequest(request + 1) }
}

function Fetch<T>({ url, children }: { url: string; children: (data: T) => ReactNode }) {
  const { data, error, retry } = useData<T>(url)
  if (error) return <div className="state" role="alert"><p>{error}</p><button onClick={retry}>Tentar novamente</button></div>
  if (data === undefined) return <div className="state" role="status">Carregando dados…</div>
  return <>{children(data)}</>
}

function Panel({ title, subtitle, action, children }: { title: string; subtitle?: string; action?: ReactNode; children: ReactNode }) {
  return <section className="panel"><header className="panel-header"><div><h2>{title}</h2>
    {subtitle && <p>{subtitle}</p>}</div>{action}</header>{children}</section>
}

function Table({ data, columns }: { data: Row[]; columns: Column[] }) {
  if (!data.length) return <div className="empty">Nenhum registro para os filtros selecionados.</div>
  return <div className="table-scroll"><table><thead><tr>{columns.map(([key, name]) =>
    <th key={key} scope="col">{name}</th>)}</tr></thead>
    <tbody>{data.map((row, index) => <tr key={index}>{columns.map(([key, , format]) =>
      <td key={key}>{(format ?? text)(row[key] ?? null)}</td>)}</tr>)}</tbody></table></div>
}

function Pagination({ page, next, setPage }: { page: number; next: boolean; setPage: (page: number) => void }) {
  return <div className="pagination"><button aria-label="Página anterior" disabled={page === 1} onClick={() => setPage(page - 1)}><ArrowLeft size={16}/></button>
    <span>Página {page}</span><button aria-label="Próxima página" disabled={!next} onClick={() => setPage(page + 1)}><ArrowRight size={16}/></button></div>
}

function RevenueChart({ data }: { data: Row[] }) {
  if (!data.some(row => Number(row.items) > 0)) return <div className="empty">Nenhuma venda no período.</div>
  return <div className="chart" role="img" aria-label="Receita mensal de produtos">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data.map(row => ({ ...row, revenue: Number(row.revenue) }))} margin={{ top: 16, right: 10, left: 0, bottom: 0 }}>
        <defs><linearGradient id="area-fill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#ff8701" stopOpacity={.2}/><stop offset="100%" stopColor="#ff8701" stopOpacity={.025}/>
        </linearGradient></defs>
        <CartesianGrid vertical={false} stroke="#ece6ee" strokeDasharray="3 4"/>
        <XAxis dataKey="period" tickFormatter={monthLabel} minTickGap={24} tickLine={false} axisLine={false} tickMargin={12}/>
        <YAxis width={58} tickFormatter={value => compact.format(value)} tickLine={false} axisLine={false}/>
        <Tooltip labelFormatter={monthLabel} formatter={value => [money(Number(value)), 'Receita']}/>
        <Area type="linear" dataKey="revenue" stroke="#ed7300" strokeWidth={2.5} fill="url(#area-fill)" isAnimationActive={false}/>
      </AreaChart>
    </ResponsiveContainer></div>
}

function CategoryBars({ data }: { data: Row[] }) {
  const total = data.reduce((sum, row) => sum + Number(row.revenue), 0)
  if (!total) return <div className="empty">Nenhuma categoria com receita.</div>
  return <div className="category-bars">{data.slice(0, 6).map(row => {
    const share = Number(row.revenue) / total
    return <div className="category-row" key={text(row.category)}>
      <div><span>{row.name}</span><strong>{pct(share)}</strong></div>
      <div className="track"><div style={{ width: share * 100 + '%' }}/></div></div>
  })}</div>
}

const regionColumns: Column[] = [['state', 'UF'], ['orders', 'Pedidos', number], ['items', 'Itens', number], ['revenue', 'Receita', money]]
const customerColumns: Column[] = [['customer_key', 'Cliente'], ['last_purchase', 'Última compra', dateLabel],
  ['frequency', 'Pedidos', number], ['monetary', 'Valor comercial', money], ['recency', 'Recência (dias)', number],
  ['days_between', 'Intervalo médio (dias)', number]]
const productColumns: Column[] = [['product_id', 'Produto'], ['category', 'Categoria', categoryLabel], ['items', 'Itens', number],
  ['revenue', 'Receita', money], ['share', 'Participação', pct], ['cumulative_share', 'Acumulado', pct], ['abc', 'Curva ABC']]

function Overview({ data, sales, source }: { data: Executive; sales: boolean; source: string }) {
  const k = data.kpis
  const metrics = [
    ['Receita de produtos', money(k.revenue), CircleDollarSign, k.growth == null ? 'Valor bruto dos itens' : pct(k.growth) + ' no período anterior'],
    ['Pedidos comerciais', number(k.orders), ShoppingBag, number(k.items) + ' itens vendidos'],
    ['Ticket médio', money(k.ticket), Activity, 'Receita por pedido comercial'],
    ['Clientes únicos', number(k.customers), Users, number(k.recurring) + ' clientes recorrentes'],
  ] as const
  return <>
    <div className="metrics">{metrics.map(([label, value, Icon, note]) =>
      <section className="metric" key={label}><div className="metric-label">{label}<span><Icon size={18}/></span></div>
        <strong>{value}</strong><small>{note}</small></section>)}</div>
    <div className="chart-grid"><Panel title="Evolução da receita" subtitle={source === 'olist' ? 'Produtos por mês · R$ · Cobertura esparsa nas pontas da base' : 'Valor de produtos por mês · R$'}
      action={<span className="legend"><i/> Receita</span>}><RevenueChart data={data.series}/></Panel>
      <Panel title="Receita por categoria" subtitle="Participação no recorte"><CategoryBars data={data.categories}/></Panel></div>
    <div className="detail-grid">
      <Panel title="Desempenho regional" subtitle="Por UF do cliente"><Table data={data.regions} columns={regionColumns}/></Panel>
      <Panel title="Indicadores operacionais"><dl className="summary">
        <div><dt>Frete dos itens</dt><dd>{money(k.freight)}</dd></div>
        <div><dt>Pagamentos dos pedidos</dt><dd>{money(k.payments)}</dd></div>
        <div><dt>Pedidos cancelados</dt><dd>{number(k.canceled)}</dd></div>
        <div><dt>Avaliação média</dt><dd>{number(k.rating)}</dd></div>
        <div><dt>Entregas em atraso</dt><dd>{pct(k.late_rate)}</dd></div>
      </dl></Panel>
    </div>
    {sales && <Panel title="Série mensal"><Table data={data.series}
      columns={ [['period', 'Mês', monthLabel], ['orders', 'Pedidos', number], ['items', 'Itens', number], ['revenue', 'Receita', money]] }/></Panel>}
  </>
}

function PagedDomain({ domain, filters }: { domain: string; filters: Filters }) {
  const [page, setPage] = useState(1)
  const url = requestUrl('/api/' + domain + '?size=12&page=' + page, filters)
  return <Fetch<Page> url={url}>{data => <>
    {domain === 'segmentation' && <Panel title="Segmentos RFM"
      subtitle={data.clustering ? 'K-Means complementar · k=' + data.clustering.k + ' · silhouette ' + number(data.clustering.silhouette) : 'Recência, frequência e valor'}>
      <Table data={data.summary ?? []} columns={ [['segment', 'Segmento'], ['customers', 'Clientes', number], ['revenue', 'Valor comercial', money]] }/></Panel>}
    <Panel title={domain === 'products' ? 'Ranking e curva ABC' : 'Histórico de clientes'}>
      <Table data={data.rows} columns={domain === 'products' ? productColumns
        : domain === 'segmentation' ? [...customerColumns, ['segment', 'Segmento'], ['cluster', 'Grupo K-Means']] : customerColumns}/>
      <Pagination page={page} next={data.has_next} setPage={setPage}/>
    </Panel>
  </>}</Fetch>
}

function ForecastPanel({ filters }: { filters: Filters }) {
  const [horizon, setHorizon] = useState(4)
  const [target, setTarget] = useState('units')
  const format = target === 'revenue' ? money : number
  return <Fetch<Forecast> url={requestUrl('/api/forecast?horizon=' + horizon + '&target=' + target, filters)}>{data =>
    <><Panel title={target === 'units' ? 'Demanda semanal' : 'Receita semanal'} subtitle={(data.history.length ? 'Histórico semanal · ' + dateLabel(data.history[0].week) + ' a ' +
        dateLabel(data.history[data.history.length - 1].week) + ' (início das semanas) · ' : '') +
        'Modelo selecionado · ' + (data.model ?? 'Histórico insuficiente') +
        (data.trend == null ? '' : ' · Variação entre blocos de oito semanas: ' + pct(data.trend))}
      action={<div className="forecast-controls"><label className="inline-field">Indicador<select value={target} onChange={e => setTarget(e.target.value)}><option value="units">Unidades</option><option value="revenue">Receita</option></select></label><label className="inline-field">Horizonte<select value={horizon} onChange={e => setHorizon(Number(e.target.value))}>
        {[2, 4, 8, 12].map(value => <option key={value} value={value}>{value} semanas</option>)}</select></label></div>}>
      {data.history.length ? <div className="chart wide" role="img" aria-label="Demanda observada e projeção semanal">
        <ResponsiveContainer width="100%" height="100%"><ChartLines data={[
          ...data.history.map((row, i) => ({ ...row, actual: Number(row[target]), projected: i === data.history.length - 1 ? Number(row[target]) : null })),
          ...data.projections.map(r => ({ week: r.week, projected: r[target] })),
        ]}><CartesianGrid strokeDasharray="3 4" vertical={false}/><XAxis dataKey="week" tickFormatter={dateLabel} minTickGap={45}/>
          <YAxis/><Tooltip labelFormatter={dateLabel} formatter={value => format(Number(value))}/><Line dataKey="actual" name="Observado" stroke="#66379a" dot={false} isAnimationActive={false}/>
          <Line dataKey="projected" name="Projeção" stroke="#f48312" strokeDasharray="5 4" dot={false} isAnimationActive={false}/>
        </ChartLines></ResponsiveContainer></div> : <div className="empty">Nenhuma semana completa no recorte.</div>}
      </Panel>
      <div className="detail-grid"><Panel title="Validação cronológica" subtitle="Seleção por origens móveis antes do teste final">
        <Table data={data.metrics} columns={ [['model', 'Modelo'], ['folds', 'Janelas'], ['mae', 'MAE', number], ['rmse', 'RMSE', number], ['wape', 'WAPE', pct]] }/></Panel>
      <Panel title="Teste final reservado" subtitle={data.holdout_start ? dateLabel(data.holdout_start) + ' a ' + dateLabel(data.holdout_end) : undefined}>
        <Table data={data.holdout} columns={ [['model', 'Modelo'], ['selected', 'Selecionado', value => value ? 'Sim' : 'Baseline'], ['mae', 'MAE', format], ['rmse', 'RMSE', format], ['wape', 'WAPE', pct]] }/></Panel></div>
      <Panel title="Projeção retrospectiva" subtitle="Modelo reajustado no histórico observado · faixa empírica quando disponível">
        <Table data={data.projections} columns={ [['week', 'Semana', dateLabel], [target, target === 'units' ? 'Unidades' : 'Receita', format], ['lower', 'Limite inferior', format], ['upper', 'Limite superior', format]] }/></Panel>
    </>}</Fetch>
}

const scenarioFields = [
  ['price', 'Preço unitário (R$)'], ['unit_cost', 'Custo unitário (R$)'],
  ['variable_expense', 'Despesa variável unitária (R$)'], ['fixed_cost', 'Custos fixos (R$)'],
  ['volume', 'Volume (un.)'], ['discount', 'Desconto (%)'],
] as const
type Scenario = Record<typeof scenarioFields[number][0], number>
function Finance({ products }: { products: Row[] }) {
  const [sku, setSku] = useState(text(products[0]?.sku))
  const [result, setResult] = useState<Row | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const selected = products.find(product => product.sku === sku)
  async function simulate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const payload = Object.fromEntries(scenarioFields.map(([name]) => [name, Number(fields.get(name))])) as Scenario
    setPending(true)
    setError('')
    try {
      const response = await fetch('/api/finance', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload) })
      if (!response.ok) throw new Error('Revise os valores do cenário.')
      setResult(await response.json())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao calcular')
      setResult(null)
    } finally { setPending(false) }
  }
  return <div className="detail-grid">
    <Panel title="Parâmetros do cenário" subtitle="Custos e produtos da operação sintética">
      <form className="scenario" onSubmit={simulate} key={sku}>
        <label>Produto<select value={sku} disabled={pending} onChange={e => { setSku(e.target.value); setResult(null); setError('') }}>
          {products.map(p => <option key={text(p.sku)} value={text(p.sku)}>{p.product}</option>)}</select></label>
        {scenarioFields.map(([name, label]) => <label key={name}>{label}<input name={name} type="number" min="0"
          max={name === 'discount' ? 100 : name === 'fixed_cost' ? 1e9 : 1e6}
          step={name === 'volume' ? 1 : .01} defaultValue={Number(selected?.[name] ?? 0)} required/></label>)}
        <button className="primary" disabled={pending}>{pending ? 'Calculando…' : 'Calcular cenário'}</button>
        {error && <p role="alert">{error}</p>}
      </form>
    </Panel>
    <Panel title="Resultado da simulação">{result ? <dl className="summary" aria-live="polite">
      {([['revenue','Receita líquida de descontos', money],['production_cost','Custos de produção',money],
        ['gross_profit','Lucro bruto',money],['gross_margin','Margem bruta',number],
        ['contribution','Margem de contribuição (R$)',money],['contribution_margin','Margem de contribuição (%)',number],
        ['operating_result','Resultado operacional',money],['break_even','Ponto de equilíbrio (un.)',number]] as Column[])
        .map(([key, label, formatter]) => <div key={key}><dt>{label}</dt><dd>{formatter?.(result[key])}</dd></div>)}</dl>
      : <div className="empty">Calcule um cenário para ver seu impacto financeiro.</div>}</Panel>
  </div>
}

function Domain({ id, filters, source }: { id: string; filters: Filters; source: string }) {
  if (id === 'executive' || id === 'sales') return <Fetch<Executive> url={requestUrl('/api/executive', filters)}>
    {data => <Overview data={data} sales={id === 'sales'} source={source}/>}</Fetch>
  if (id === 'products' || id === 'customers' || id === 'segmentation') return <>
    <PagedDomain domain={id} filters={filters}/>
    {id === 'products' && <Fetch<Basket> url={requestUrl('/api/basket', filters)}>{data =>
      <Panel title="Associação entre categorias" subtitle={number(data.multi_item) + ' cestas com múltiplos itens · ' + number(data.multicategory) + ' com múltiplas categorias, entre ' + number(data.transactions) + ' cestas elegíveis'}>
        <Table data={data.rules} columns={ [['antecedent','Antecedente',categoryLabel], ['consequent','Consequente',categoryLabel],
          ['together','Cestas',number], ['support','Suporte',pct], ['confidence','Confiança',pct], ['lift','Lift',number]] }/>
      </Panel>}</Fetch>}
    {id === 'customers' && <Fetch<Row[]> url={requestUrl('/api/cohorts', filters)}>{data =>
      <Panel title="Coortes de retenção" subtitle="Coorte definida pela primeira compra no histórico">
        <Table data={data} columns={ [['cohort','Coorte',monthLabel], ['month_index','Mês desde a 1ª compra',number],
          ['active','Clientes ativos',number], ['cohort_size','Tamanho da coorte',number], ['retention','Retenção',pct]] }/>
      </Panel>}</Fetch>}
  </>
  if (id === 'forecast') return <ForecastPanel filters={filters}/>
  if (id === 'inventory') return <Fetch<{ rows: Row[] }> url="/api/inventory">{data =>
    <Panel title="Posição de estoque" subtitle="Último dia da janela de 90 dias · operação sintética">
      <Table data={data.rows} columns={ [['product','Produto'], ['material','Material'], ['material_units','Consumo de material',number],
        ['stock','Saldo',number], ['capacity','Capacidade',number], ['lead_time','Lead time (dias)',number], ['turnover','Giro',number], ['coverage','Cobertura (dias)',number],
        ['safety_stock','Estoque de segurança',number], ['reorder_point','Ponto de reposição',number], ['reorder_units','Reposição sugerida',number],
        ['at_risk','Risco',v => v ? 'Abaixo do ponto' : 'Regular']] }/></Panel>}</Fetch>
  if (id === 'finance') return <>
    <Fetch<Row[]> url="/api/finance/products">{products => <>
      <Finance products={products}/>
      <Panel title="Rentabilidade por produto" subtitle="Vendas e preços de referência da operação sintética">
        <Table data={products} columns={ [['product','Produto'], ['volume','Volume',number], ['revenue','Receita',money],
          ['gross_profit','Lucro bruto',money], ['contribution','Contribuição',money], ['operating_result','Resultado',money]] }/>
      </Panel>
    </>}</Fetch>
    <Fetch<Row[]> url="/api/finance/categories">{data => <Panel title="Rentabilidade por categoria">
      <Table data={data} columns={ [['category','Categoria'], ['units','Volume',number], ['revenue','Receita',money],
        ['gross_profit','Lucro bruto',money], ['contribution','Contribuição',money], ['operating_result','Resultado',money]] }/>
    </Panel>}</Fetch>
  </>
  if (id === 'logistics') return <Fetch<Logistics> url={requestUrl('/api/logistics', filters)}>{data => <>
    <div className="metrics">{([['delivery_days','Prazo médio (dias)',number], ['p90','P90 de entrega (dias)',number],
      ['late_rate','Entregas em atraso',pct], ['correlation','Correlação prazo × nota',number]] as Column[])
      .map(([key, title, fmt]) => <section className="metric" key={key}><span>{title}</span><strong>{fmt?.(data.summary[key])}</strong></section>)}</div>
    <div className="chart-grid"><Panel title="Distribuição dos prazos" subtitle="Pedidos por faixa de 5 dias">
      {data.distribution.length ? <div className="chart" role="img" aria-label="Distribuição de dias para entrega">
        <ResponsiveContainer width="100%" height="100%"><BarChart data={data.distribution}>
          <CartesianGrid vertical={false} strokeDasharray="3 4"/><XAxis dataKey="days"/><YAxis/>
          <Tooltip formatter={value => [number(Number(value)), 'Pedidos']}/><Bar dataKey="orders" fill="#9156c1" isAnimationActive={false}/>
        </BarChart></ResponsiveContainer></div> : <div className="empty">Sem entregas no recorte.</div>}</Panel>
      <Panel title="Tempo estimado e realizado"><dl className="summary">
        <div><dt>Processamento médio (dias)</dt><dd>{number(data.summary.processing_days)}</dd></div>
        <div><dt>Diferença média vs. estimativa</dt><dd>{number(data.summary.mean_delay)}</dd></div>
        <div><dt>Entregas com avaliação</dt><dd>{number(data.summary.scored)}</dd></div>
      </dl></Panel></div>
    <div className="detail-grid"><Panel title="Prazos por UF"><Table data={data.regions}
      columns={ [['state','UF'], ['deliveries','Entregas',number], ['days','Prazo médio',number], ['late_rate','Atrasos',pct]] }/></Panel>
      <Panel title="Atrasos por categoria"><Table data={data.categories}
        columns={ [['category','Categoria',categoryLabel], ['deliveries','Entregas com prazo',number], ['late_rate','Atrasos',pct]] }/></Panel></div>
  </>}</Fetch>
  if (id === 'quality') return <Fetch<Row[]> url="/api/quality">{data =>
    <Panel title="Reconciliação da última carga" subtitle="Triagem por esquema, chaves, tipos e integridade referencial">
      <Table data={data} columns={ [['dataset','Tabela'], ['raw_rows','Bronze',number], ['invalid_rows','Inválidos',number],
        ['duplicate_rows','Duplicados',number], ['null_cells','Campos vazios',number], ['silver_rows','Silver',number],
        ['orphan_rows','Órfãos',number]] }/></Panel>}</Fetch>
  if (id === 'export') return <Panel title="Arquivos CSV" subtitle="As exportações respeitam os filtros aplicados nesta página">
    <div className="downloads">{[['series','Série diária'], ['products','Ranking de produtos'], ['customers','Clientes']]
      .map(([domain,label]) => <a key={domain} href={requestUrl('/api/export/' + domain, filters)} download>
        <span>{label}</span><ArrowDownToLine size={17}/></a>)}</div></Panel>
  return <Panel title="Como ler os indicadores" subtitle={source === 'olist' ? 'Histórico Olist' : 'Demonstração sintética · semente 42'}>
    <dl className="summary methodology">
      <div><dt>Receita de produtos</dt><dd>Soma do preço dos itens de pedidos comerciais, sem frete.</dd></div>
      <div><dt>Pedidos comerciais</dt><dd>Pedidos com status diferente de cancelado ou indisponível. Cada pedido é contado uma vez.</dd></div>
      <div><dt>Filtro de categoria</dt><dd>Restringe a receita aos itens da categoria. Pagamentos e avaliações representam pedidos inteiros.</dd></div>
      <div><dt>Recorrência</dt><dd>Dois ou mais pedidos comerciais no recorte, agrupados pelo identificador persistente do cliente.</dd></div>
      <div><dt>Curva ABC</dt><dd>Ordena produtos por receita e usa os limiares acumulados de 80% e 95%.</dd></div>
      <div><dt>Projeção retrospectiva</dt><dd>Usa semanas completas e backtesting cronológico. As faixas resumem erros históricos.</dd></div>
      <div><dt>Simulações</dt><dd>Estoque, custos e personalização são cenários independentes da base comercial.</dd></div>
      <div><dt>Logística</dt><dd>Compara a data real com a estimada. A correlação com nota descreve uma associação.</dd></div>
    </dl></Panel>
}

const descriptions: Record<string, string> = {
  executive: 'Receita, pedidos e clientes no período selecionado.',
  sales: 'Série mensal e composição do faturamento bruto de produtos.',
  products: 'Ranking, concentração de receita e associação entre categorias.',
  customers: 'Valor comercial, recorrência e retenção por coorte.',
  segmentation: 'Compare hábitos de compra por recência, frequência e valor.',
  forecast: 'Backtesting e projeção a partir da última semana completa.',
  inventory: 'Cobertura, consumo de materiais e reposição em uma operação sintética.',
  finance: 'Calcule o impacto de descontos, custos e volume sobre a rentabilidade.',
  logistics: 'Prazos de entrega, atrasos e satisfação por região.',
  quality: 'Linhas recebidas, tratadas e excluídas na carga do warehouse.',
  methodology: 'Definições, escopo e origem das medidas.',
  export: 'Baixe dados processados para análise em ferramentas de BI.',
}

function Application({ options }: { options: Options }) {
  const [id, setId] = useState(location.hash.slice(1) || 'executive')
  const [drawer, setDrawer] = useState(false)
  const [draft, setDraft] = useState<Filters>(blank)
  const [filters, setFilters] = useState<Filters>(blank)
  useEffect(() => {
    const change = () => { setId(location.hash.slice(1) || 'executive'); setDrawer(false) }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  const active = navigation.find(item => item.id === id) ?? navigation[0]
  const hasFilters = !['inventory','finance','quality','methodology'].includes(active.id)
  const demo = options.source !== 'olist'
  const simulation = ['inventory', 'finance'].includes(active.id)
  const context = simulation ? 'Business Simulation — Mavih' : 'Retail Analytics'
  const source = simulation ? 'Operação sintética Mavih' : demo ? 'Demonstração sintética' : 'Histórico Olist'
  const filterKey = JSON.stringify(filters)
  return <div className="layout">
    <button className="backdrop" hidden={!drawer} aria-label="Fechar navegação" onClick={() => setDrawer(false)}/>
    <aside className={'sidebar ' + (drawer ? 'open' : '')}>
      <a href="#executive" className="brand" aria-label="Mavih, visão executiva">
        <span className="brand-mark"><BarChart3 size={23}/></span>
        <span><strong>Mavih<span>.</span></strong><small>INTELIGÊNCIA COMERCIAL</small></span>
      </a>
      <nav aria-label="Módulos" onClick={() => setDrawer(false)}>
        {[...new Set(navigation.map(item => item.group))].map(group =>
          <div className="nav-group" key={group}><p>{group}</p>
            {navigation.filter(item => item.group === group).map(({ id, label, icon: Icon }) =>
              <a href={'#' + id} aria-current={id === active.id ? 'page' : undefined} key={id}><Icon size={17}/><span>{label}</span></a>)}</div>)}
      </nav>
      <div className="sidebar-foot"><span className="status-dot"/><span>Warehouse conectado</span></div>
    </aside>
    <div className="workspace">
      <header className="topbar"><button className="mobile-menu" aria-label="Abrir navegação" aria-expanded={drawer} onClick={() => setDrawer(!drawer)}>{drawer ? <X/> : <Menu/>}</button>
        <span>{context} <b>/</b> <strong>{active.label}</strong></span>
        <span className={'source ' + (simulation || demo ? 'demo' : '')}><i/>{source}</span>
      </header>
      <main>
        <header className="page-header"><div><h1>{active.label}</h1><p>{descriptions[active.id]}</p></div>
          {active.id === 'executive' && <a className="button" href="#export"><ArrowDownToLine size={17}/> Exportar dados <ArrowUpRight size={15}/></a>}
        </header>
        {hasFilters && <form className="filters" onSubmit={e => { e.preventDefault(); setFilters(draft) }}>
          <label><span><CalendarDays size={14}/> Início</span><input aria-label="Data inicial" type="date" min={options.start} max={draft.end || options.end}
            value={draft.start || options.start} onChange={e => setDraft({ ...draft, start: e.target.value })}/></label>
          <label><span><CalendarDays size={14}/> Fim</span><input aria-label="Data final" type="date" min={draft.start || options.start} max={options.end}
            value={draft.end || options.end} onChange={e => setDraft({ ...draft, end: e.target.value })}/></label>
          <label><span>Categoria</span><div className="select-wrap"><select aria-label="Categoria" value={draft.category} onChange={e => setDraft({ ...draft, category: e.target.value })}>
            <option value="">Todas as categorias</option>{options.categories.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
          </select><ChevronDown size={14}/></div></label>
          <label><span>UF do cliente</span><div className="select-wrap"><select aria-label="UF do cliente" value={draft.state} onChange={e => setDraft({ ...draft, state: e.target.value })}>
            <option value="">Todas as UFs</option>{options.states.map(state => <option key={state}>{state}</option>)}
          </select><ChevronDown size={14}/></div></label>
          <button className="primary"><Filter size={16}/> Aplicar</button>
          {(Object.values(draft).some(Boolean) || Object.values(filters).some(Boolean)) &&
            <button type="button" className="clear" onClick={() => { setDraft(blank); setFilters(blank) }}>Limpar</button>}
        </form>}
        <div className="content"><Domain key={active.id + filterKey} id={active.id} filters={filters} source={options.source}/></div>
        <footer>Fonte: {simulation ? source : demo ? source : 'Brazilian E-Commerce Public Dataset by Olist'}
          {simulation ? ' · Semente 43' : ' · Período da base ' + dateLabel(options.start) + ' a ' + dateLabel(options.end)}</footer>
      </main>
    </div>
  </div>
}

createRoot(document.getElementById('root')!).render(
  <Fetch<Options> url="/api/options">{data => <Application options={data}/>}</Fetch>,
)
