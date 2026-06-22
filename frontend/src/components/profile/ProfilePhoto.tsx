interface ProfilePhotoProps {
  photoUrl?: string;
  firstName: string;
  lastName: string;
}

/**
 * Props for the ProfilePhoto component.
 * 
 * @typedef {Object} ProfilePhotoProps
 * @property {string} [photoUrl] - Optional URL to the profile picture.
 * @property {string} firstName - User's first name for the placeholder.
 * @property {string} lastName - User's last name for the placeholder.
 */

/**
 * A component that displays a user's profile photo, or a placeholder with initials if no photo is available.
 * 
 * @param {ProfilePhotoProps} props - The component props.
 * @returns {JSX.Element} The rendered ProfilePhoto component.
 */
export default function ProfilePhoto({
  photoUrl,
  firstName,
  lastName,
}: ProfilePhotoProps) {
  if (photoUrl) {
    return <img src={photoUrl} alt="Profile" className="profile-photo" />;
  }

  return (
    <div className="profile-photo-placeholder">
      {firstName[0]}
      {lastName[0]}
    </div>
  );
}
