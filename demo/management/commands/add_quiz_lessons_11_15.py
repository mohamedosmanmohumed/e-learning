from django.core.management.base import BaseCommand
from demo.models import Course, Module, Quiz, Question, Answer


class Command(BaseCommand):
    help = 'Add the New Concept English quiz to the Lessons 11-15 module'

    def handle(self, *args, **options):
        # Get the course and module
        try:
            course = Course.objects.get(id=5, title='New Concept English Book 1')
            # Try both regular hyphen and en-dash
            module = Module.objects.filter(course=course, title__icontains='Lessons 11').first()
            if not module:
                raise Module.DoesNotExist
        except (Course.DoesNotExist, Module.DoesNotExist):
            self.stdout.write(self.style.ERROR('Course or module not found. Please ensure "New Concept English Book 1" with "Lessons 11-15" module exists.'))
            return

        # Create or update the quiz
        quiz, created = Quiz.objects.get_or_create(
            module=module,
            defaults={
                'title': 'Simple Quiz: Lessons 39–54',
                'description': 'Test your knowledge of Lessons 39-54',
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
                'question_text': '1. "Is there _____ milk in the bottle?"',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) a', False),
                    ('b) any', True),
                    ('c) some', False),
                ]
            },
            {
                'question_text': '2. "Do you like coffee?" "Yes, I _____."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) do', True),
                    ('b) am', False),
                    ('c) like', False),
                ]
            },
            {
                'question_text': '3. I like lamb, but my husband _____.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) don\'t', False),
                    ('b) doesn\'t', True),
                    ('c) isn\'t', False),
                ]
            },
            {
                'question_text': '4. She comes _____ Spain.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) from', True),
                    ('b) at', False),
                    ('c) on', False),
                ]
            },
            {
                'question_text': '5. "Where do you come from?" "I come _____ Greece."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) in', False),
                    ('b) from', True),
                    ('c) to', False),
                ]
            },
        ]

        # Part B: Fill in the Blanks
        part_b_questions = [
            {
                'question_text': '6. There is _____ loaf of bread on the table.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) a', True),
                    ('b) some', False),
                    ('c) any', False),
                ]
            },
            {
                'question_text': '7. There is _____ coffee on the table, too.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) a', False),
                    ('b) some', True),
                    ('c) any', False),
                ]
            },
            {
                'question_text': '8. No, I don\'t want _____ bread.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) a', False),
                    ('b) some', False),
                    ('c) any', True),
                ]
            },
            {
                'question_text': '9. I _____ like milk in my coffee.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) don\'t', True),
                    ('b) doesn\'t', False),
                    ('c) isn\'t', False),
                ]
            },
            {
                'question_text': '10. He _____ like chicken.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) don\'t', False),
                    ('b) doesn\'t', True),
                    ('c) isn\'t', False),
                ]
            },
        ]

        # Part C: Choose the Best Word
        part_c_questions = [
            {
                'question_text': '11. The ship is going _____ the bridge. (under / between)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) under', True),
                    ('b) between', False),
                ]
            },
            {
                'question_text': '12. The aeroplane is flying _____ the village. (over / along)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) over', True),
                    ('b) along', False),
                ]
            },
            {
                'question_text': '13. The girl is sitting _____ her mother and her father. (between / off)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) between', True),
                    ('b) off', False),
                ]
            },
            {
                'question_text': '14. In summer, the weather is always _____ in June, July, and August. (hot / cold)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) hot', True),
                    ('b) cold', False),
                ]
            },
        ]

        # Part D: Short Grammar & Sentence Practice
        part_d_questions = [
            {
                'question_text': '15. We come from Germany, but Dimitri _____ from Greece.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) come', False),
                    ('b) comes', True),
                    ('c) coming', False),
                ]
            },
            {
                'question_text': '16. The sun _____ early in spring and summer.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) rise', False),
                    ('b) rises', True),
                    ('c) rising', False),
                ]
            },
            {
                'question_text': '17. She doesn\'t like the winter, but she _____ the summer.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) like', False),
                    ('b) likes', True),
                    ('c) liking', False),
                ]
            },
            {
                'question_text': '18. "Does the sun rise early?" "Yes, it _____."',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) do', False),
                    ('b) does', True),
                ]
            },
        ]

        # Combine all questions
        all_questions = part_a_questions + part_b_questions + part_c_questions + part_d_questions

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
