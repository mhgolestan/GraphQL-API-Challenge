# GraphQL API Challenge

A Django + GraphQL API for managing users and their deployed apps.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

3. Load fixtures:
```bash
python manage.py loaddata initial_data.json
```

4. Run the server:
```bash
python manage.py runserver
```

Or using ASGI with uvicorn:
```bash
uvicorn wasmer_api.asgi:application
```

## GraphQL Endpoint

The GraphQL endpoint is available at: `http://localhost:8000/graphql/`

## Example Queries

### Get User by ID
```graphql
query getUser {
  node(id: "u_hobbyuser001abcdefghijk") {
    ... on UserNode {
      id
      username
      plan
    }
  }
}
```

### Get App by ID
```graphql
query getApp {
  node(id: "app_hobbyapp001abcdefghij") {
    ... on AppNode {
      id
      active
    }
  }
}
```

### Upgrade Account
```graphql
mutation {
  upgradeAccount(userId: "u_hobbyuser001abcdefghijk") {
    success
    user {
      id
      username
      plan
    }
    error
  }
}
```

### Downgrade Account
```graphql
mutation {
  downgradeAccount(userId: "u_prouser001abcdefghijkl") {
    success
    user {
      id
      username
      plan
    }
    error
  }
}
```

## Features

- User model with custom ID format: `u_[a-Z0-9]+`
- DeployedApp model with custom ID format: `app_[a-Z0-9]+`
- GraphQL relay.Node interface support
- Dataloaders for efficient batch loading
- Async Django ORM operations throughout
- Account upgrade/downgrade mutations

