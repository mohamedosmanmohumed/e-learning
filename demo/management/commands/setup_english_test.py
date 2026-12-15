from django.core.management.base import BaseCommand
from django.db import transaction
from demo.models import EnglishLevelTest, Course, Module, Instructor, Quiz, Question, Answer
import json
import os


class Command(BaseCommand):
    help = 'Automatically set up English Level Test with comprehensive questions from JSONL file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='demo/management/commands/question_bank_full.jsonl',
            help='Path to the JSONL file containing questions (default: demo/management/commands/question_bank_full.jsonl)'
        )

    def handle(self, *args, **options):
        jsonl_file = options['file']
        self.stdout.write(f'Setting up English Level Test from {jsonl_file}...')

        # Load questions from JSONL file
        questions_data = self.load_questions_from_jsonl(jsonl_file)
        if not questions_data:
            self.stdout.write(self.style.ERROR('No questions found in the file!'))
            return

        self.stdout.write(f'Loaded {len(questions_data)} questions from file.')

        with transaction.atomic():
            # Create or get instructor for the test
            instructor, created = Instructor.objects.get_or_create(
                full_name='English Language Expert',
                defaults={
                    'title': 'Language Assessment Specialist',
                    'bio': 'Automated system for English proficiency testing',
                    'is_approved': True
                }
            )
            if created:
                self.stdout.write(f'Created instructor: {instructor.full_name}')

            # Create a course for the test questions
            course, created = Course.objects.get_or_create(
                title='English Proficiency Assessment',
                defaults={
                    'instructor': instructor,
                    'category': 'languages',
                    'description': 'Comprehensive English language assessment covering grammar, vocabulary, and comprehension across CEFR levels A1-C2',
                    'is_published': True,
                    'is_free': True,
                    'price': 0
                }
            )
            if created:
                self.stdout.write(f'Created course: {course.title}')

            # Create module for the test
            module, created = Module.objects.get_or_create(
                course=course,
                title='English Level Assessment',
                defaults={
                    'description': 'Test your English proficiency across multiple skill areas and CEFR levels',
                    'order': 1
                }
            )
            if created:
                self.stdout.write(f'Created module: {module.title}')

            # Create quiz
            quiz, created = Quiz.objects.get_or_create(
                module=module,
                defaults={
                    'title': 'English Proficiency Quiz',
                    'description': 'Answer all questions to assess your English level based on CEFR standards',
                    'pass_percentage': 40,
                    'time_limit_minutes': None
                }
            )
            if created:
                self.stdout.write(f'Created quiz: {quiz.title}')

            # Create three test modes
            test_modes = [
                {
                    'title': 'English Level Test - Quick Check',
                    'test_mode': 'quick',
                    'description': 'Quick English level check - rough level with margin of error of about one level',
                    'total_questions': 18,
                    'time_limit_minutes': 10,
                },
                {
                    'title': 'English Level Test - Standard',
                    'test_mode': 'standard',
                    'description': 'Standard English level test - reliable CEFR level for most users',
                    'total_questions': 30,
                    'time_limit_minutes': 25,
                },
                {
                    'title': 'English Level Test - Full',
                    'test_mode': 'full',
                    'description': 'Full English level test - more precise level, when result matters more',
                    'total_questions': 55,
                    'time_limit_minutes': 45,
                }
            ]

            for mode_config in test_modes:
                english_test, created = EnglishLevelTest.objects.get_or_create(
                    test_mode=mode_config['test_mode'],
                    defaults={
                        'title': mode_config['title'],
                        'description': mode_config['description'],
                        'total_questions': mode_config['total_questions'],
                        'time_limit_minutes': mode_config['time_limit_minutes'],
                        'is_active': True
                    }
                )
                if created:
                    self.stdout.write(f'Created {mode_config["test_mode"]} test mode: {mode_config["title"]}')
                else:
                    # Update existing test
                    english_test.title = mode_config['title']
                    english_test.description = mode_config['description']
                    english_test.total_questions = mode_config['total_questions']
                    english_test.time_limit_minutes = mode_config['time_limit_minutes']
                    english_test.is_active = True
                    english_test.save()
                    self.stdout.write(f'Updated {mode_config["test_mode"]} test mode: {mode_config["title"]}')

            # Add questions from JSONL file
            questions_created = 0
            questions_updated = 0

            for idx, q_data in enumerate(questions_data):
                question, created = Question.objects.get_or_create(
                    quiz=quiz,
                    question_text=q_data['question'],
                    defaults={
                        'question_type': 'multiple_choice',
                        'order': idx + 1
                    }
                )
                if created:
                    self.stdout.write(f'Created question {idx + 1}: {q_data["question"][:50]}...')
                    questions_created += 1
                else:
                    questions_updated += 1

                # Add answers - clear existing first to avoid duplicates
                Answer.objects.filter(question=question).delete()

                # Create answers from options
                for a_idx, option_text in enumerate(q_data['options']):
                    is_correct = (option_text == q_data['answer'])
                    Answer.objects.create(
                        question=question,
                        answer_text=option_text,
                        is_correct=is_correct,
                        order=a_idx + 1
                    )

        self.stdout.write(self.style.SUCCESS(
            f'\n✓ English Level Test setup complete!\n'
            f'  - {questions_created} new questions added\n'
            f'  - {questions_updated} existing questions updated\n'
            f'  - Total questions in database: {len(questions_data)}\n'
            f'  - Three test modes created:\n'
            f'    • Quick Check: 18 questions, 10 minutes\n'
            f'    • Standard: 30 questions, 25 minutes (recommended)\n'
            f'    • Full Test: 55 questions, 45 minutes\n'
            f'  - Test is now available at /english-test/\n'
            f'  - No login required for visitors'
        ))

    def load_questions_from_jsonl(self, file_path):
        """Load questions from JSONL file"""
        questions = []
        try:
            # Try to find the file relative to project root
            if not os.path.isabs(file_path):
                # Check if file exists in the expected location
                if os.path.exists(file_path):
                    pass  # Use as-is
                else:
                    # Try to find it in the management commands directory
                    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
                    file_path = os.path.join(base_dir, file_path)

            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            data = json.loads(line)
                            # Convert JSONL format to our internal format
                            question_data = {
                                'id': data.get('id', ''),
                                'level': data.get('level', ''),
                                'skill': data.get('skill', ''),
                                'question': data.get('question', ''),
                                'options': data.get('options', []),
                                'answer': data.get('answer', '')
                            }
                            questions.append(question_data)
                        except json.JSONDecodeError as e:
                            self.stdout.write(self.style.WARNING(f'Skipping invalid JSON line: {e}'))
                            continue

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'File not found: {file_path}'))
            return []
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error reading file: {e}'))
            return []

        return questions
