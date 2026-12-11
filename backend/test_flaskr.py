import json
import os
import unittest

from flaskr import create_app
from models import Category, Question, db


class TriviaTestCase(unittest.TestCase):
    """This class represents the trivia test case"""

    def setUp(self):
        """Define test variables and initialize app."""
        test_database_url = os.environ.get("TEST_DATABASE_URL")
        if not test_database_url:
            raise RuntimeError("Set TEST_DATABASE_URL before running tests.")
        self.app = create_app({"SQLALCHEMY_DATABASE_URI": test_database_url})
        self.client = self.app.test_client

        self.new_question = {
            'question': 'What is the capital of France?',
            'answer': 'Paris',
            'difficulty': 1,
            'category': 3
        }

    def delete_test_question(self, question_id):
        with self.app.app_context():
            question = db.session.get(Question, question_id)
            if question is not None:
                question.delete()

    def insert_test_question(self):
        with self.app.app_context():
            question = Question(**self.new_question)
            question.insert()
            question_id = question.id
        self.addCleanup(self.delete_test_question, question_id)
        return question_id

    def test_get_categories(self):
        res = self.client().get('/categories')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertTrue(len(data['categories']))

    def test_get_paginated_questions(self):
        res = self.client().get('/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertTrue(data['total_questions'])
        self.assertTrue(len(data['questions']))
        self.assertTrue(len(data['categories']))

    def test_404_sent_requesting_beyond_valid_page(self):
        res = self.client().get('/questions?page=1000')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertEqual(data['success'], False)
        self.assertEqual(data['message'], 'resource not found')

    def test_invalid_pages_return_400(self):
        client = self.client()
        for page in ('-1', '0', 'letters', '1.5', ''):
            with self.subTest(page=page):
                responses = (
                    client.get('/questions', query_string={'page': page}),
                    client.get(
                        '/categories/1/questions',
                        query_string={'page': page},
                    ),
                    client.post(
                        '/categories/1/questions',
                        query_string={'page': page},
                    ),
                    client.post(
                        '/questions',
                        query_string={'page': page},
                        json={'searchTerm': 'title'},
                    ),
                )
                for response in responses:
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.get_json()['error'], 400)

    def test_second_page_returns_different_questions(self):
        client = self.client()
        first_page = client.get('/questions')
        second_page = client.get('/questions?page=2')
        self.assertEqual(first_page.status_code, 200)
        self.assertEqual(second_page.status_code, 200)
        first = first_page.get_json()
        second = second_page.get_json()
        first_ids = {question['id'] for question in first['questions']}
        second_ids = {question['id'] for question in second['questions']}
        self.assertTrue(first_ids.isdisjoint(second_ids))
        self.assertEqual(first['total_questions'], second['total_questions'])

    def test_delete_question(self):
        # Insert a temporary question so this test is always repeatable
        with self.app.app_context():
            temp_question = Question(
                question='Temp question to delete?',
                answer='Yes',
                category=1,
                difficulty=1
            )
            temp_question.insert()
            question_id = temp_question.id

        res = self.client().delete(f'/questions/{question_id}')
        data = json.loads(res.data)

        with self.app.app_context():
            deleted_question = Question.query.filter(
                Question.id == question_id
            ).one_or_none()

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertEqual(data['deleted'], question_id)
        self.assertIsNone(deleted_question)

    def test_404_if_question_does_not_exist(self):
        res = self.client().delete('/questions/99999')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 404)
        self.assertEqual(data['success'], False)
        self.assertEqual(data['message'], 'resource not found')

    def test_create_new_question(self):
        for numbers in ({}, {'category': '3', 'difficulty': '1'}):
            with self.subTest(numbers=numbers):
                res = self.client().post(
                    '/questions', json={**self.new_question, **numbers}
                )
                data = res.get_json()
                self.assertEqual(res.status_code, 200)
                self.assertTrue(data['success'])
                question_id = data['created']
                self.addCleanup(self.delete_test_question, question_id)

                with self.app.app_context():
                    created = db.session.get(Question, question_id)
                    self.assertIsNotNone(created)
                    self.assertEqual(
                        created.format(),
                        {'id': question_id, **self.new_question},
                    )

    def test_put_question_updates_existing_row(self):
        question_id = self.insert_test_question()
        client = self.client()
        changes = {
            'question': 'Updated trivia question for the persistence test?',
            'answer': 'Updated answer',
            'category': 2,
            'difficulty': 4,
        }
        stored = {'id': question_id, **changes}
        url = f'/questions/{question_id}'
        for _ in range(2):
            response = client.put(
                url, json={**changes, 'category': '2', 'difficulty': '4'}
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.get_json(), {'success': True, 'question': stored}
            )

        with self.app.app_context():
            self.assertEqual(
                db.session.get(Question, question_id).format(), stored
            )

        response = client.get('/categories/2/questions')
        self.assertEqual(response.status_code, 200)
        self.assertIn(stored, response.get_json()['questions'])

    def test_put_question_returns_404_for_missing_question(self):
        response = self.client().put(
            '/questions/99999', json=self.new_question
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 404)

    def test_invalid_put_leaves_original_question_in_database(self):
        question_id = self.insert_test_question()
        client = self.client()
        url = f'/questions/{question_id}'
        rejected_fields = {**self.new_question, 'category': 99999}
        rejected_fields['answer'] = 'Changed'
        for fields, expected_status in (
            ({'question': 'Only one field'}, 400),
            (['Not a JSON object'], 400),
            ({**self.new_question, 'difficulty': False}, 400),
            (rejected_fields, 422),
        ):
            with self.subTest(fields=fields):
                response = client.put(url, json=fields)
                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(response.get_json()['error'], expected_status)
                with self.app.app_context():
                    question = db.session.get(Question, question_id)
                    self.assertEqual(
                        question.format(),
                        {'id': question_id, **self.new_question},
                    )

    def test_400_if_question_creation_missing_fields(self):
        res = self.client().post(
            '/questions', json={'question': 'Incomplete?'}
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertEqual(data['success'], False)
        self.assertEqual(data['message'], 'bad request')

    def test_create_question_with_unknown_category_returns_422(self):
        fields = {
            **self.new_question,
            'question': 'This invalid category must prevent insertion',
            'category': 99999,
        }
        response = self.client().post('/questions', json=fields)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.get_json(),
            {'success': False, 'error': 422, 'message': 'unprocessable'},
        )
        with self.app.app_context():
            created = Question.query.filter_by(question=fields['question'])
            self.assertIsNone(created.first())

    def test_non_object_or_malformed_json_returns_400(self):
        client = self.client()
        for endpoint in ('/questions', '/quizzes'):
            with self.subTest(endpoint=endpoint):
                responses = (
                    client.post(endpoint, json=['question']),
                    client.post(
                        endpoint, data='{', content_type='application/json'
                    ),
                )
                for response in responses:
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.get_json()['error'], 400)

    def test_invalid_question_and_search_fields_return_400(self):
        client = self.client()
        for body in (
            {**self.new_question, 'question': ['invalid']},
            {**self.new_question, 'answer': ' '},
            {**self.new_question, 'category': True},
            {**self.new_question, 'difficulty': 1.5},
            {'searchTerm': None},
        ):
            with self.subTest(body=body):
                response = client.post('/questions', json=body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['error'], 400)

    def test_search_questions_with_results(self):
        res = self.client().post('/questions', json={'searchTerm': 'title'})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertTrue(data['total_questions'])
        self.assertTrue(len(data['questions']))

    def test_search_questions_without_results(self):
        res = self.client().post(
            '/questions', json={'searchTerm': 'zzzznonexistent'}
        )
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertEqual(data['total_questions'], 0)
        self.assertEqual(len(data['questions']), 0)

    def test_get_questions_by_category(self):
        res = self.client().get('/categories/1/questions')
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertEqual(data['current_category'], 'Science')
        self.assertTrue(len(data['questions']))
        for question in data['questions']:
            self.assertEqual(question['category'], 1)

    def test_404_get_questions_by_invalid_category(self):
        client = self.client()
        for method in ('GET', 'POST'):
            with self.subTest(method=method):
                res = client.open('/categories/9999/questions', method=method)
                data = res.get_json()
                self.assertEqual(res.status_code, 404)
                self.assertFalse(data['success'])
                self.assertEqual(data['message'], 'resource not found')

    def test_play_quiz_specific_category(self):
        res = self.client().post('/quizzes', json={
            'previous_questions': [20],
            'quiz_category': {'type': 'Science', 'id': '1'}
        })
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertIsNotNone(data['question'])
        self.assertEqual(data['question']['category'], 1)
        self.assertNotEqual(data['question']['id'], 20)

    def test_play_quiz_all_categories(self):
        res = self.client().post('/quizzes', json={
            'previous_questions': [],
            'quiz_category': {'type': 'click', 'id': 0}
        })
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(data['success'], True)
        self.assertIsNotNone(data['question'])

    def test_play_quiz_returns_null_when_category_is_exhausted(self):
        with self.app.app_context():
            questions = Question.query.filter_by(category=1).all()
            previous_questions = [question.id for question in questions]
        self.assertTrue(previous_questions)
        response = self.client().post('/quizzes', json={
            'quiz_category': {'id': 1},
            'previous_questions': previous_questions,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(), {'success': True, 'question': None}
        )

    def test_400_play_quiz_missing_body(self):
        res = self.client().post('/quizzes', json={})
        data = json.loads(res.data)

        self.assertEqual(res.status_code, 400)
        self.assertEqual(data['success'], False)
        self.assertEqual(data['message'], 'bad request')

    def test_invalid_quiz_fields_return_400(self):
        client = self.client()
        for body in (
            {'quiz_category': []},
            {'quiz_category': {'id': 'text'}},
            {'quiz_category': {'id': -1}},
            {'quiz_category': {'id': 0}, 'previous_questions': '1'},
            {'quiz_category': {'id': 0}, 'previous_questions': [True]},
        ):
            with self.subTest(body=body):
                response = client.post('/quizzes', json=body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()['error'], 400)


class TriviaFreshDatabaseTestCase(unittest.TestCase):
    def test_empty_categories_returns_404(self):
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})
        response = app.test_client().get('/categories')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.get_json(),
            {'success': False, 'error': 404, 'message': 'resource not found'},
        )

    def test_flask_created_schema_returns_integer_category(self):
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})
        with app.app_context():
            category = Category(type='Science')
            db.session.add(category)
            db.session.flush()
            question = Question(
                question='What is H2O?', answer='Water',
                category=category.id, difficulty=1,
            )
            question.insert()

        response = app.test_client().get('/questions')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['questions'][0]['category'], 1)

    def test_filtered_pages_keep_total_and_id_order(self):
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})
        with app.app_context():
            science = Category(type='Science')
            sports = Category(type='Sports')
            db.session.add_all([science, sports])
            db.session.flush()
            science_id = science.id
            db.session.add_all(
                Question(f'Science {number}', 'Answer', science_id, 1)
                for number in range(1, 13)
            )
            db.session.add(Question('Sports question', 'Answer', sports.id, 1))
            db.session.commit()

        client = app.test_client()
        cases = (
            ('POST', '/questions', {'json': {'searchTerm': 'SCIENCE'}}),
            ('GET', f'/categories/{science_id}/questions', {}),
            ('POST', f'/categories/{science_id}/questions', {}),
        )
        for method, url, options in cases:
            for page, expected_ids in ((2, [11, 12]), (10**30, [])):
                with self.subTest(method=method, url=url, page=page):
                    response = client.open(
                        url, method=method, query_string={'page': page},
                        **options,
                    )
                    self.assertEqual(response.status_code, 200)
                    data = response.get_json()
                    self.assertEqual(data['total_questions'], 12)
                    self.assertEqual(
                        [question['id'] for question in data['questions']],
                        expected_ids,
                    )

    def test_search_matches_literal_percent_underscore_and_slash(self):
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})
        with app.app_context():
            db.session.add_all(
                Question(text, 'Answer', None, 1)
                for text in ('A 50% discount', 'An A_B pattern', 'A/B', 'ACB')
            )
            db.session.commit()

        client = app.test_client()
        for term, expected in (
            ('%', 'A 50% discount'),
            ('a_b', 'An A_B pattern'),
            ('a/b', 'A/B'),
        ):
            with self.subTest(term=term):
                response = client.post('/questions', json={'searchTerm': term})
                self.assertEqual(response.status_code, 200)
                data = response.get_json()
                self.assertEqual(data['total_questions'], 1)
                self.assertEqual(data['questions'][0]['question'], expected)


if __name__ == "__main__":
    unittest.main()
