# Full Stack Trivia API Backend

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL and the `psql` command-line client

### Installing Dependencies

From the project root, create a virtual environment and install the backend dependencies.

```bash
python -m venv .venv
# macOS and Linux
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

On Windows PowerShell, run these commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

For the browser interface, open a second terminal in `frontend` and run `npm ci`. The bundled Webpack version needs the OpenSSL legacy provider when running on Node.js 24. Start the frontend with the commands for your shell.

```bash
NODE_OPTIONS=--openssl-legacy-provider npm start
```

```powershell
$env:NODE_OPTIONS = '--openssl-legacy-provider'
npm start
```

The frontend runs at `http://localhost:3000` and proxies API requests to Flask on port 5000.

### Database Setup

From `backend`, create the databases as a PostgreSQL administrator and set a password for the local `student` role when prompted.

```bash
psql -U postgres -d postgres -f setup-trivia.sql
psql -U postgres -d postgres -c '\password student'
psql -U postgres -d postgres -f setup-test.sql
```

Load the starter data once into each empty database.

```bash
psql -U postgres -d trivia -v ON_ERROR_STOP=1 --single-transaction -f trivia.psql
psql -U postgres -d trivia_test -v ON_ERROR_STOP=1 --single-transaction -f trivia.psql
```

Set the connection URLs in the terminal where you run Flask or the tests. Replace `YOUR_URL_ENCODED_PASSWORD` with the URL-encoded password you set for `student`. Use `trivia_test` for the tests because they create and delete questions.

```bash
export DATABASE_URL='postgresql://student:YOUR_URL_ENCODED_PASSWORD@localhost:5432/trivia'
export TEST_DATABASE_URL='postgresql://student:YOUR_URL_ENCODED_PASSWORD@localhost:5432/trivia_test'
```

On Windows PowerShell, set the same variables as follows.

```powershell
$env:DATABASE_URL = 'postgresql://student:YOUR_URL_ENCODED_PASSWORD@localhost:5432/trivia'
$env:TEST_DATABASE_URL = 'postgresql://student:YOUR_URL_ENCODED_PASSWORD@localhost:5432/trivia_test'
```

#### Upgrade a database created by an older version of Flask's models

Databases initialized with `trivia.psql` already use integer category IDs.
If your tables were created by the older Flask models, stop Flask and run
this migration from `backend` as a database administrator.

```bash
psql -U postgres -d trivia -f migrate-question-category.sql
```

Use `trivia_test` in place of `trivia` if the test database also has the old
schema. The migration keeps existing questions and converts numeric category
strings to integers. If a value cannot be converted or references a missing
category, PostgreSQL rolls back the migration. Correct the affected values
before retrying.

### Running the Server

From the `backend` directory:

```bash
python -m flask --app flaskr run --debug
```

The API runs at `http://127.0.0.1:5000`.

### Running Tests

From the `backend` directory:

```bash
python test_flaskr.py -v
```

The suite checks that questions can be created, read, replaced, and deleted
through the API and verifies the resulting rows in PostgreSQL. It also
covers API errors and uses an isolated SQLite database for empty-table and
fresh-schema cases.

---

## API Reference

### Base URL

- Local development: `http://127.0.0.1:5000`
- Authentication: None required.

### Error Handling

Errors are returned as JSON objects in the following format:

```json
{
  "success": false,
  "error": 404,
  "message": "resource not found"
}
```

Supported error codes:
- `400`: Bad Request
- `404`: Resource Not Found
- `405`: Method Not Allowed
- `422`: Unprocessable
- `500`: Internal Server Error

---

### Endpoints

#### 1. `GET /categories`
Returns a dictionary of all available categories (`id: type`).

- **Request Parameters:** None.
- **Sample Request:**
  ```bash
  curl http://127.0.0.1:5000/categories
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "categories": {
      "1": "Science",
      "2": "Art",
      "3": "Geography",
      "4": "History",
      "5": "Entertainment",
      "6": "Sports"
    }
  }
  ```
- **Errors:** Returns `404` if there are no categories.

---

#### 2. `GET /questions`
Returns a paginated list of questions (10 per page), total question count, categories dictionary, and `current_category`.

- **Query Parameters:**
  - `page` (optional, positive integer, default `1`): Page number to retrieve.
- **Sample Request:**
  ```bash
  curl http://127.0.0.1:5000/questions?page=1
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "questions": [
      {
        "id": 2,
        "question": "What movie earned Tom Hanks his third straight Oscar nomination, in 1996?",
        "answer": "Apollo 13",
        "category": 5,
        "difficulty": 4
      }
    ],
    "total_questions": 19,
    "categories": {
      "1": "Science",
      "2": "Art",
      "3": "Geography",
      "4": "History",
      "5": "Entertainment",
      "6": "Sports"
    },
    "current_category": null
  }
  ```
- **Errors:** Returns `400` for an invalid page number or `404` if the requested page has no questions.

---

#### 3. `DELETE /questions/<int:question_id>`
Deletes the question with the given ID.

- **Path Parameters:**
  - `question_id` (integer): ID of the question to delete.
- **Sample Request:**
  ```bash
  curl -X DELETE http://127.0.0.1:5000/questions/23
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "deleted": 23
  }
  ```
- **Errors:** Returns `404` if no question exists with `question_id`, or `422` if deletion fails.

---

#### 4. `PUT /questions/<int:question_id>`
Replaces all editable fields on an existing question and returns the updated
question.

- **Path Parameters:**
  - `question_id` (integer): ID of the question to update.
- **Request Body (JSON):**
  - `question` (nonblank string, required)
  - `answer` (nonblank string, required)
  - `category` (positive integer or decimal string, required)
  - `difficulty` (positive integer or decimal string, required)
- **Sample Request:**
  ```bash
  curl -X PUT http://127.0.0.1:5000/questions/25 \
    -H "Content-Type: application/json" \
    -d '{"question": "What is the capital of Spain?", "answer": "Madrid", "category": 3, "difficulty": 2}'
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "question": {
      "id": 25,
      "question": "What is the capital of Spain?",
      "answer": "Madrid",
      "category": 3,
      "difficulty": 2
    }
  }
  ```
- **Errors:** Returns `400` for a missing or invalid body or field, `404` when the question is missing, or `422` if the database rejects the update.

---

#### 5. `POST /questions` (Create a Question)
Creates a new trivia question.

- **Request Body (JSON):**
  - `question` (nonblank string, required)
  - `answer` (nonblank string, required)
  - `category` (positive integer or decimal string, required)
  - `difficulty` (positive integer or decimal string, required)
- **Sample Request:**
  ```bash
  curl -X POST http://127.0.0.1:5000/questions \
    -H "Content-Type: application/json" \
    -d '{"question": "What is the capital of France?", "answer": "Paris", "category": 3, "difficulty": 1}'
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "created": 25
  }
  ```
- **Errors:** Returns `400` if the JSON body or any required field is missing or invalid, or `422` if insertion fails.

---

#### 6. `POST /questions` (Search Questions)
Searches questions whose text contains `searchTerm` (case-insensitive). Characters such as `%` and `_` match themselves. Returns up to 10 matches per page and the total count across all pages. If the page has no matches, returns `200` with an empty `questions` array.

- **Query Parameters:**
  - `page` (optional, positive integer, default `1`): Page number to retrieve.
- **Request Body (JSON):**
  - `searchTerm` (string, required)
- **Sample Request:**
  ```bash
  curl -X POST http://127.0.0.1:5000/questions \
    -H "Content-Type: application/json" \
    -d '{"searchTerm": "title"}'
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "questions": [
      {
        "id": 5,
        "question": "Whose autobiography is entitled 'I Know Why the Caged Bird Sings'?",
        "answer": "Maya Angelou",
        "category": 4,
        "difficulty": 2
      },
      {
        "id": 6,
        "question": "What was the title of the 1990 fantasy directed by Tim Burton about a young man with multi-bladed appendages?",
        "answer": "Edward Scissorhands",
        "category": 5,
        "difficulty": 3
      }
    ],
    "total_questions": 2,
    "current_category": null
  }
  ```
- **Errors:** Returns `400` for an invalid JSON body, search term, or page number.

---

#### 7. `GET /categories/<int:category_id>/questions` and `POST /categories/<int:category_id>/questions`
Returns up to 10 questions per page for the specified category and the total count across all pages. If the category exists but the page has no results, returns `200` with an empty `questions` array.

- **Path Parameters:**
  - `category_id` (integer): ID of the category.
- **Query Parameters:**
  - `page` (optional, positive integer, default `1`): Page number to retrieve.
- **Sample Requests:**
  ```bash
  curl http://127.0.0.1:5000/categories/1/questions
  curl -X POST 'http://127.0.0.1:5000/categories/1/questions?page=1'
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "questions": [
      {
        "id": 20,
        "question": "What is the heaviest organ in the human body?",
        "answer": "The Liver",
        "category": 1,
        "difficulty": 4
      }
    ],
    "total_questions": 3,
    "current_category": "Science"
  }
  ```
- **Errors:** Returns `400` for an invalid page number or `404` if `category_id` does not exist.

---

#### 8. `POST /quizzes`
Returns a random question from the selected category (or all categories when `id` is `0`) that is not in `previous_questions`. Returns `"question": null` when no matching questions remain.

- **Request Body (JSON):**
  - `previous_questions` (optional array, default `[]`): IDs of questions already asked, as positive integers or decimal strings.
  - `quiz_category` (required object): Its optional `id` is a nonnegative integer or decimal string. The default `0` selects all categories.
- **Sample Request:**
  ```bash
  curl -X POST http://127.0.0.1:5000/quizzes \
    -H "Content-Type: application/json" \
    -d '{"previous_questions": [20], "quiz_category": {"id": 1}}'
  ```
- **Sample Response (`200 OK`):**
  ```json
  {
    "success": true,
    "question": {
      "id": 21,
      "question": "Who discovered penicillin?",
      "answer": "Alexander Fleming",
      "category": 1,
      "difficulty": 3
    }
  }
  ```
- **Errors:** Returns `400` for a missing or invalid JSON body or invalid quiz fields.
