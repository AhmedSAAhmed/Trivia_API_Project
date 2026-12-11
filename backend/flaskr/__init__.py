import random

from flask import Flask, abort, jsonify, request
from flask_cors import CORS
from sqlalchemy.exc import SQLAlchemyError

from models import Category, Question, db, setup_db

QUESTIONS_PER_PAGE = 10
MAX_DATABASE_INTEGER = 2**31 - 1


def parse_integer(value, *, minimum=1, maximum=None):
    """Validate a JSON integer or a decimal string from a form or URL."""
    if isinstance(value, str) and value.isdecimal():
        try:
            value = int(value)
        except ValueError:
            abort(400)

    if type(value) is not int or value < minimum:
        abort(400)
    if maximum is not None and value > maximum:
        abort(400)
    return value


def read_json_object():
    """Read a JSON request body that must be an object."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400)
    return body


def question_fields(body):
    """Validate the complete set of fields for creating or replacing a row."""
    question = body.get('question')
    answer = body.get('answer')
    if not isinstance(question, str) or not question.strip():
        abort(400)
    if not isinstance(answer, str) or not answer.strip():
        abort(400)
    return {
        'question': question,
        'answer': answer,
        'category': parse_integer(
            body.get('category'), maximum=MAX_DATABASE_INTEGER
        ),
        'difficulty': parse_integer(
            body.get('difficulty'), maximum=MAX_DATABASE_INTEGER
        ),
    }


def paginate_questions(query, page):
    """Return the serialized page and the total number of matching rows."""
    total_questions = query.count()
    offset = (page - 1) * QUESTIONS_PER_PAGE
    if offset >= total_questions:
        return [], total_questions

    page_questions = (
        query.order_by(Question.id)
        .limit(QUESTIONS_PER_PAGE)
        .offset(offset)
        .all()
    )
    return [question.format() for question in page_questions], total_questions


def create_app(test_config=None):
    """Configure Flask, then register the API routes."""
    app = Flask(__name__)
    if test_config is None:
        setup_db(app)
    else:
        setup_db(app, test_config.get('SQLALCHEMY_DATABASE_URI'))
    CORS(app, resources={r"/*": {"origins": "*"}})

    @app.after_request
    def after_request(response):
        response.headers.add(
            "Access-Control-Allow-Headers", "Content-Type,Authorization,true"
        )
        response.headers.add(
            "Access-Control-Allow-Methods", "GET,PUT,POST,DELETE,OPTIONS"
        )
        return response

    @app.route('/categories', methods=['GET'])
    def retrieve_categories():
        categories = Category.query.order_by(Category.id).all()

        if len(categories) == 0:
            abort(404)

        return jsonify({
            'success': True,
            'categories': {
                category.id: category.type for category in categories
            }
        })

    @app.route('/questions', methods=['GET'])
    def retrieve_questions():
        page = parse_integer(request.args.get('page', 1))
        current_questions, total_questions = paginate_questions(
            Question.query, page
        )

        if len(current_questions) == 0:
            abort(404)

        categories = Category.query.order_by(Category.id).all()

        return jsonify({
            'success': True,
            'questions': current_questions,
            'total_questions': total_questions,
            'categories': {
                category.id: category.type for category in categories
            },
            'current_category': None
        })

    @app.route('/questions/<int:question_id>', methods=['PUT'])
    def update_question(question_id):
        fields = question_fields(read_json_object())
        question = db.session.get(Question, question_id, with_for_update=True)
        if question is None:
            abort(404)

        for field, value in fields.items():
            setattr(question, field, value)

        updated_question = question.format()
        try:
            question.update()
        except SQLAlchemyError:
            db.session.rollback()
            abort(422)
        return jsonify({'success': True, 'question': updated_question})

    @app.route('/questions/<int:question_id>', methods=['DELETE'])
    def delete_question(question_id):
        question = Question.query.filter_by(id=question_id).first()
        if question is None:
            abort(404)
        try:
            question.delete()
            return jsonify({
                'success': True,
                'deleted': question_id
            })
        except Exception as e:
            print(e)
            abort(422)

    @app.route("/questions", methods=["POST"])
    def create_or_search_question():
        """Search when searchTerm is present, otherwise create a question."""
        body = read_json_object()

        if "searchTerm" in body:
            search_term = body["searchTerm"]
            if not isinstance(search_term, str):
                abort(400)
            page = parse_integer(request.args.get("page", 1))
            matching_questions = Question.query.filter(
                Question.question.icontains(search_term, autoescape=True)
            )
            current_questions, total_questions = paginate_questions(
                matching_questions, page
            )
            return jsonify({
                "success": True,
                "questions": current_questions,
                "total_questions": total_questions,
                "current_category": None
            })

        new_question = Question(**question_fields(body))
        try:
            new_question.insert()
        except SQLAlchemyError:
            db.session.rollback()
            abort(422)
        return jsonify({'success': True, 'created': new_question.id})

    @app.route(
        '/categories/<int:category_id>/questions', methods=['GET', 'POST']
    )
    def retrieve_questions_by_category(category_id):
        page = parse_integer(request.args.get('page', 1))
        category = Category.query.filter_by(id=category_id).one_or_none()

        if category is None:
            abort(404)

        category_questions = Question.query.filter_by(category=category_id)
        current_questions, total_questions = paginate_questions(
            category_questions, page
        )

        return jsonify({
            'success': True,
            'questions': current_questions,
            'total_questions': total_questions,
            'current_category': category.type
        })

    @app.route('/quizzes', methods=['POST'])
    def play_quiz():
        """Return a question that has not been asked in this quiz."""
        body = read_json_object()

        previous_questions = body.get('previous_questions', [])
        quiz_category = body.get('quiz_category')

        if not isinstance(quiz_category, dict):
            abort(400)
        if not isinstance(previous_questions, list):
            abort(400)

        category_id = parse_integer(
            quiz_category.get('id', 0), minimum=0, maximum=MAX_DATABASE_INTEGER
        )
        previous_questions = [
            parse_integer(question_id, maximum=MAX_DATABASE_INTEGER)
            for question_id in previous_questions
        ]

        if category_id == 0:
            selection = Question.query.filter(
                Question.id.notin_(previous_questions)
            ).all()
        else:
            selection = Question.query.filter(
                Question.category == category_id,
                Question.id.notin_(previous_questions)
            ).all()

        question = random.choice(selection).format() if selection else None

        return jsonify({
            'success': True,
            'question': question
        })

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'success': False,
            'error': 400,
            'message': 'bad request'
        }), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'error': 404,
            'message': 'resource not found'
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            'success': False,
            'error': 405,
            'message': 'method not allowed'
        }), 405

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({
            'success': False,
            'error': 422,
            'message': 'unprocessable'
        }), 422

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            'success': False,
            'error': 500,
            'message': 'internal server error'
        }), 500

    return app
