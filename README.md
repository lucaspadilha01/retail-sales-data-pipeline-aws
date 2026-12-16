# Pipeline de dados de vendas na AWS

Pipeline em lote que leva os dados de um banco transacional (MySQL) até um modelo estrela em Parquet, consultável por SQL, com a infraestrutura definida em Terraform.

**Cenário:** um varejista de miniaturas quer saber quais linhas de produto vendem mais e de onde vêm as vendas, sem rodar consultas pesadas no banco de produção.

## Arquitetura

```mermaid
flowchart LR
    A[(Amazon RDS<br/>MySQL)] -->|JDBC| B[AWS Glue<br/>PySpark]
    B -->|Parquet + Snappy| C[(Amazon S3<br/>camada gold)]
    B -->|registra tabelas| D[Glue Data Catalog]
    C --> E[Amazon Athena]
    D --> E
    E --> F[Jupyter<br/>dashboard]
    T[Terraform] -.provisiona.-> B
    T -.provisiona.-> D
```

| Etapa | Ferramenta | Papel no projeto |
|---|---|---|
| Origem | Amazon RDS (MySQL) | Banco transacional normalizado |
| Extração e transformação | AWS Glue 4.0, PySpark, Spark SQL | Lê por JDBC e monta o modelo estrela |
| Armazenamento | Amazon S3, Parquet, Snappy | Formato colunar para análise |
| Catálogo | AWS Glue Data Catalog | Esquema das tabelas |
| Consulta | Amazon Athena | SQL direto sobre o S3 |
| Visualização | Jupyter, awswrangler, seaborn, ipywidgets | Dashboard interativo |
| Infraestrutura | Terraform, IAM | Recursos reproduzíveis e permissões |

## Modelo de dados

```mermaid
erDiagram
    dim_customers ||--o{ fact_orders : customerNumber
    dim_products  ||--o{ fact_orders : productCode
    dim_locations ||--o{ fact_orders : locationKey
```

`fact_orders` tem uma linha por item de pedido, com quantidade, preço, valor, custo e status.

## Resultados

Pedidos de janeiro de 2003 a maio de 2005:

| Indicador | Valor |
|---|---|
| Itens de pedido | 2.996 |
| Vendas totais (todos os status) | US$ 9,60 milhões |
| Já enviadas (`Shipped`) | US$ 8,87 milhões |
| Margem bruta sobre o total | US$ 3,83 milhões (39,8%) |
| País líder | EUA, 34% das vendas |
| Linha líder | Classic Cars, 40% das vendas |

![Vendas por país](docs/img/sales_by_country.png)

![Vendas por linha de produto](docs/img/sales_by_product_line.png)

> Os números e gráficos acima vêm da execução local ([local/run_local.py](local/run_local.py)), que roda em SQLite o mesmo SQL de transformação usado no Glue.

### Camada gold no S3

Captura da execução da versão inicial deste pipeline em um laboratório AWS:

![Tabelas gravadas no S3](docs/img/s3_gold_layer.png)

## Decisões técnicas

**Chave própria para localidade.** Ligar vendas à localidade só pelo código postal inflava o total: cidades diferentes compartilham o mesmo código, e cada venda era contada mais de uma vez.

| Junção | Total calculado |
|---|---|
| Por código postal | US$ 11,34 milhões (18% acima) |
| Por `locationKey` (país, estado, cidade e código postal) | US$ 9,60 milhões (igual à origem) |

Há testes para esse caso em [tests/](tests/).

**Reexecução sem duplicar.** A carga é completa: o job limpa a saída anterior antes de gravar.

**Menor privilégio.** O papel do Glue usa a política gerenciada do serviço e acesso de S3 limitado aos buckets do projeto.

**SQL testável fora da nuvem.** As consultas ficam em [glue/transforms.py](glue/transforms.py), separadas do job.

## Estrutura

```
glue/         job do Glue e SQL do modelo estrela
terraform/    infraestrutura
sql/          consultas analíticas
dashboard/    notebook do dashboard
local/        execução local e geração dos gráficos
tests/        testes do modelo
```

## Como executar

### Localmente, sem conta AWS

Baixe o [MySQL Sample Database](https://www.mysqltutorial.org/getting-started-with-mysql/mysql-sample-database/), salve o `.sql` em `data/` e rode:

```bash
pip install matplotlib
python -m unittest discover tests
python local/run_local.py data/mysqlsampledatabase.sql
```

### Na AWS

Pré-requisitos: RDS MySQL com a base carregada, buckets S3 para dados, scripts e estado do Terraform, e uma subnet com acesso ao RDS e ao S3.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
cp backend.hcl.example backend.hcl
export TF_VAR_db_password='...'
terraform init -backend-config=backend.hcl
terraform apply
aws glue start-job-run --job-name retail-sales-etl
```

Depois, `pip install -r requirements.txt` e abra o notebook em `dashboard/`.

## Limitações e próximos passos

- A versão reestruturada foi testada localmente, mas ainda não foi implantada de novo na AWS.
- A senha do banco vai para a conexão do Glue e para o estado do Terraform. O próximo passo é usar o AWS Secrets Manager.
- Carga completa a cada execução; uma evolução é a carga incremental.
- Sem orquestração nem agendamento.
- Sem CI para testes e validação do Terraform.

## Origem

Projeto desenvolvido a partir de um laboratório do programa de Engenharia de Dados da DeepLearning.AI e AWS, depois reestruturado e corrigido. O conjunto de dados é o MySQL Sample Database, do mysqltutorial.org.
