from django.core.management.base import BaseCommand
from demo.models import Course, Module, Quiz, Question, Answer


class Command(BaseCommand):
    help = 'Add the New Concept English quiz to the First 5 Lessons module'

    def handle(self, *args, **options):
        # Get the course and module
        try:
            course = Course.objects.get(id=5, title='New Concept English Book 1')
            module = Module.objects.get(course=course, title='First 5 Lessons')
        except (Course.DoesNotExist, Module.DoesNotExist):
            self.stdout.write(self.style.ERROR('Course or module not found. Please ensure "New Concept English Book 1" with "First 5 Lessons" module exists.'))
            return

        # Create or update the quiz
        quiz, created = Quiz.objects.get_or_create(
            module=module,
            defaults={
                'title': 'Simple Quiz: Lessons 1–17',
                'description': 'Test your knowledge of Lessons 1-17',
                'pass_percentage': 60
            }
        )

        if created:
            self.stdout.write(self.style.SUCCESS(f'Created quiz: {quiz.title}'))
        else:
            self.stdout.write(self.style.WARNING(f'Quiz already exists: {quiz.title}'))
            # Clear existing questions
            quiz.questions.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing questions'))

        # Part A: Multiple Choice Questions
        part_a_questions = [
            {
                'question_text': '1. "Is this your handbag?" - "Yes, _____."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) it is', True),
                    ('b) she is', False),
                    ('c) they are', False),
                ]
            },
            {
                'question_text': '2. "What\'s your job?" - "I\'m _____ engineer."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) a', False),
                    ('b) an', True),
                    ('c) the', False),
                ]
            },
            {
                'question_text': '3. Stella is from Spain. She is _____.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) French', False),
                    ('b) Swedish', False),
                    ('c) Spanish', True),
                ]
            },
            {
                'question_text': '4. "_____ shirt is that?" - "It\'s Tim\'s shirt."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) Who', False),
                    ('b) Whose', True),
                    ('c) What', False),
                ]
            },
            {
                'question_text': '5. "Are you Swedish?" - "No, we _____."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) isn\'t', False),
                    ('b) aren\'t', True),
                    ('c) am not', False),
                ]
            },
        ]

        # Part B: Fill in the Blanks
        part_b_questions = [
            {
                'question_text': '6. Robert _____ Italian.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) is', True),
                    ('b) am', False),
                    ('c) are', False),
                ]
            },
            {
                'question_text': '7. Those girls _____ very pretty.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) is', False),
                    ('b) am', False),
                    ('c) are', True),
                ]
            },
            {
                'question_text': '8. I _____ a new student.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) is', False),
                    ('b) am', True),
                    ('c) are', False),
                ]
            },
            {
                'question_text': '9. Alice is a student. This is _____ car.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) my', False),
                    ('b) her', True),
                    ('c) his', False),
                ]
            },
            {
                'question_text': '10. Paul is here. That is _____ coat.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) my', False),
                    ('b) her', False),
                    ('c) his', True),
                ]
            },
        ]

        # Part C: Choose the Best Word
        part_c_questions = [
            {
                'question_text': '11. The opposite of tall is _____. (short / cold)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) short', True),
                    ('b) cold', False),
                ]
            },
            {
                'question_text': '12. The opposite of hot is _____. (clean / cold)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) clean', False),
                    ('b) cold', True),
                ]
            },
            {
                'question_text': '13. The opposite of clean is _____. (dirty / old)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) dirty', True),
                    ('b) old', False),
                ]
            },
            {
                'question_text': '14. Someone who is not busy is _____. (lazy / smart)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) lazy', True),
                    ('b) smart', False),
                ]
            },
        ]

        # Combine all questions
        all_questions = part_a_questions + part_b_questions + part_c_questions

        # Add questions to the quiz
        for idx, q_data in enumerate(all_questions, start=1):
            question = Question.objects.create(
                quiz=quiz,
                question_text=q_data['question_text'],
                question_type=q_data['question_type'],
                order=idx
            )
            self.stdout.write(f'Created question {idx}: {q_data["question_text"][:50]}...')

            # Add answers
            for ans_idx, (ans_text, is_correct) in enumerate(q_data['answers']):
                Answer.objects.create(
                    question=question,
                    answer_text=ans_text,
                    is_correct=is_correct,
                    order=ans_idx
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully added {len(all_questions)} questions to the quiz!'))
