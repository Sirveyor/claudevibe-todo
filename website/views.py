import calendar
from datetime import date, time

from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.views import LoginView
from django.http import Http404
from django.shortcuts import render, redirect

from .forms import ProfileForm, UserInfoForm
from .models import Profile, Todo

DAY_START_HOUR = 4
DAY_END_HOUR = 22

def home(request):
	context = {}
	if request.user.is_authenticated:
		today = date.today()
		try:
			year = int(request.GET.get('year', today.year))
			month = int(request.GET.get('month', today.month))
			if not (1 <= month <= 12):
				raise ValueError
			date(year, month, 1)
		except (ValueError, TypeError):
			year, month = today.year, today.month

		cal = calendar.Calendar(firstweekday=6)
		weeks = cal.monthdayscalendar(year, month)

		prev_month, prev_year = (12, year - 1) if month == 1 else (month - 1, year)
		next_month, next_year = (1, year + 1) if month == 12 else (month + 1, year)

		todo_days = set(
			Todo.objects.filter(user=request.user, date__year=year, date__month=month)
			.values_list('date__day', flat=True)
		)

		context.update({
			'weeks': weeks,
			'month_name': calendar.month_name[month],
			'year': year,
			'month': month,
			'today': today,
			'prev_year': prev_year,
			'prev_month': prev_month,
			'next_year': next_year,
			'next_month': next_month,
			'todo_days': todo_days,
		})
	return render(request, 'home.html', context)

@login_required
def day_view(request, year, month, day):
	try:
		selected_date = date(year, month, day)
	except ValueError:
		raise Http404("Invalid date")

	if request.method == 'POST':
		action = request.POST.get('action')
		if action == 'add':
			title = request.POST.get('title', '').strip()
			hour = request.POST.get('hour', '')
			hour = int(hour) if hour.isdigit() else None
			if title and hour is not None and DAY_START_HOUR <= hour <= DAY_END_HOUR:
				Todo.objects.create(user=request.user, date=selected_date, hour=hour, title=title)
		elif action == 'toggle':
			todo_id = request.POST.get('todo_id', '')
			if todo_id.isdigit():
				todo = Todo.objects.filter(user=request.user, pk=todo_id).first()
				if todo:
					todo.done = not todo.done
					todo.save()
		elif action == 'delete':
			todo_id = request.POST.get('todo_id', '')
			if todo_id.isdigit():
				Todo.objects.filter(user=request.user, pk=todo_id).delete()
		return redirect('day_detail', year=year, month=month, day=day)

	todos_by_hour = {}
	for todo in Todo.objects.filter(user=request.user, date=selected_date):
		todos_by_hour.setdefault(todo.hour, []).append(todo)

	hours = [
		{
			'hour': hour,
			'label': time(hour=hour).strftime('%I:%M %p').lstrip('0'),
			'todos': todos_by_hour.get(hour, []),
		}
		for hour in range(DAY_START_HOUR, DAY_END_HOUR + 1)
	]
	return render(request, 'day.html', {'date': selected_date, 'hours': hours})

@login_required
def profile_view(request):
	profile, _ = Profile.objects.get_or_create(user=request.user)

	if request.method == 'POST' and request.POST.get('form_type') == 'password':
		user_form = UserInfoForm(instance=request.user)
		profile_form = ProfileForm(instance=profile)
		password_form = PasswordChangeForm(request.user, request.POST)
		if password_form.is_valid():
			user = password_form.save()
			update_session_auth_hash(request, user)
			messages.success(request, "Your password has been changed.")
			return redirect('profile')
	elif request.method == 'POST':
		user_form = UserInfoForm(request.POST, instance=request.user)
		profile_form = ProfileForm(request.POST, instance=profile)
		password_form = PasswordChangeForm(request.user)
		if user_form.is_valid() and profile_form.is_valid():
			user_form.save()
			profile_form.save()
			messages.success(request, "Your profile has been updated.")
			return redirect('home')
	else:
		user_form = UserInfoForm(instance=request.user)
		profile_form = ProfileForm(instance=profile)
		password_form = PasswordChangeForm(request.user)

	for form in (user_form, profile_form, password_form):
		for field in form.fields.values():
			field.widget.attrs['class'] = 'form-control'

	return render(request, 'profile.html', {
		'user_form': user_form,
		'profile_form': profile_form,
		'password_form': password_form,
	})

class CustomLoginView(LoginView):
	def form_valid(self, form):
		messages.success(self.request, "You have successfully logged in.")
		return super().form_valid(form)

	def get_form(self, form_class=None):
		form = super().get_form(form_class)
		for field in form.fields.values():
			field.widget.attrs['class'] = 'form-control'
		return form

def register(request):
	if request.method == 'POST':
		form = UserCreationForm(request.POST)
	else:
		form = UserCreationForm()
	for field in form.fields.values():
		field.widget.attrs['class'] = 'form-control'
	if request.method == 'POST' and form.is_valid():
		user = form.save()
		login(request, user)
		messages.success(request, "You have successfully logged in.")
		return redirect('home')
	return render(request, 'registration/register.html', {'form': form})
